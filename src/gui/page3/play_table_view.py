import os
import re
from PySide6.QtCore import QModelIndex, Qt, QObject, Signal, QPersistentModelIndex
from PySide6.QtGui import QAction, QBrush, QResizeEvent
from PySide6.QtWidgets import QFrame, QWidget, QTableView, QHeaderView
from typing import Any, Optional, Union

from src.core.basemodels import TrackMark
from src.core.i18n import g_i18n
from src.core.kanban import ResourceState
from src.core.settings import g_settings
from src.external import open_in_explorer
from src.gui.app_context import app_context
from src.gui.color_theme import current_theme
from src.gui.components.custom_table_item_model import CustomTableItemModel


class PlayTableItemModel(CustomTableItemModel):

    _RESOURCE_STATE_QBRUSHS = {
        ResourceState.LOSSLESS: QBrush(current_theme.LOSSLESS_COLOR),
        ResourceState.LOSSY: QBrush(current_theme.LOSSY_COLOR),
        ResourceState.MISSING: QBrush(current_theme.MISSING_COLOR),
    }

    _LISTENED_BACKGROUND_QBRUSHES = QBrush(current_theme.LISTENED_BACKGROUND_COLOR)
    _LISTENED_FOREGROUND_QBRUSHES = QBrush(current_theme.LISTENED_FOREGROUND_COLOR)

    def setup_event(self) -> None:
        app_context.pinned_tk_changed.connect(self.reset_model)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)

        self.headers: list[str] = [g_i18n.UI_20260101_112211, g_i18n.UI_20260101_112210, g_i18n.UI_20260101_112212, 
                                   g_i18n.UI_20260403_082901, g_i18n.UI_20260403_082902, g_i18n.UI_20260403_082903]

        # AlbumKanban i Track j
        self.kanban_ij: list[tuple[int, int]] = []
        self.playing_ij: Optional[tuple[int, int]] = None

        self.setup_event()

    def reset_model(self) -> None:
        self.beginResetModel()

        self.kanban_ij = [(i, j) 
                          for i, ak in enumerate(app_context.pinned_tk.album_kanbans)
                          for j, t in enumerate(ak.album.tracks)] if app_context.pinned_tk else []
        self.playing_ij = None

        # sort by Title column by default
        self.sort_args = (1, Qt.SortOrder.AscendingOrder)
        # no filter by default
        self.filters = {}

        self._apply_filters()

        self.endResetModel()

    def get_row_of_playing_ij(self) -> Optional[int]:
        row = next((r for r, p in enumerate(self.layout_ps) if self.kanban_ij[p] == self.playing_ij), None)
        return row

    # ----------override ----------

    def data(self, index: Union[QModelIndex, QPersistentModelIndex], role: Optional[Qt.ItemDataRole] = None) -> Any:
        row, col = index.row(), index.column()

        if not index.isValid() or row >= len(self.layout_ps) or col >= len(self.headers):
            return None

        i, j = self.kanban_ij[self.layout_ps[row]]

        if role == Qt.ItemDataRole.ForegroundRole:
            if col == 0:
                return self._RESOURCE_STATE_QBRUSHS[app_context.pinned_tk.album_kanbans[i].track_resource_states[j]]
            if g_settings.ui_render_mark and app_context.pinned_tk.album_kanbans[i].album.tracks[j].mark != TrackMark.UNKNOWN:
                return self._LISTENED_FOREGROUND_QBRUSHES
 
        if role == Qt.ItemDataRole.BackgroundRole and g_settings.ui_render_mark:
            if app_context.pinned_tk.album_kanbans[i].album.tracks[j].mark != TrackMark.UNKNOWN:
                return self._LISTENED_BACKGROUND_QBRUSHES

        if role == Qt.ItemDataRole.TextAlignmentRole:
            if col == 0:
                return Qt.AlignmentFlag.AlignRight
            if col in [4, 5]:
                return Qt.AlignmentFlag.AlignCenter

        if role == Qt.ItemDataRole.DisplayRole and col == 5:
            mark = self._get_data(col, i, j)
            return {TrackMark.UNKNOWN: "", TrackMark.LISTENED: "1", TrackMark.FAVOURITE: "🤍"}[mark]

        # DisplayRole, EditRole
        if role in [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole]:
            return str(self._get_data(col, i, j))

        return None

    def headerData(self, section: int, orientation: Qt.Orientation,
                   role: Qt.ItemDataRole = Qt.ItemDataRole.DisplayRole) -> Any:
        if not self.layout_ps:
            return

        if orientation == Qt.Orientation.Vertical and self.layout_ps and self.kanban_ij[self.layout_ps[section]] == self.playing_ij:
            return "🎵"

        return super().headerData(section, orientation, role)

    def flags(self, index: Union[QModelIndex, QPersistentModelIndex]) -> Qt.ItemFlag:
        if index.column() == 0:
            return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        
        return super().flags(index)

    def setData(self, index: Union[QModelIndex, QPersistentModelIndex], value: Any, role: Qt.ItemDataRole = Qt.ItemDataRole.EditRole) -> bool:
        row, col = index.row(), index.column()

        if not index.isValid() or row >= len(self.layout_ps) or col >= len(self.headers):
            return False

        if role != Qt.ItemDataRole.EditRole:
            return False

        i, j = self.kanban_ij[self.layout_ps[row]]
        old_hash = hash(app_context.pinned_tk.album_kanbans[i].album)

        if col == 1:
            app_context.pinned_tk.album_kanbans[i].album.tracks[j].title = value
        elif col == 2:
            app_context.pinned_tk.album_kanbans[i].album.tracks[j].artist = value
        elif col == 3:
            app_context.pinned_tk.album_kanbans[i].album.album = value
        elif col == 4:
            app_context.pinned_tk.album_kanbans[i].album.date = value
        elif col == 5:
            app_context.pinned_tk.album_kanbans[i].album.tracks[j].mark = int(value)

        if old_hash == hash(app_context.pinned_tk.album_kanbans[i].album):
            return False

        app_context.pinned_tk.album_kanbans[i].clear_cache()
        self.dataChanged.emit(index, index, [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole])
        return True

    def set_filter(self, column: int, text: str) -> None:
        if not app_context.pinned_tk:
            return
        super().set_filter(column, text)

    def _apply_filters(self) -> None:
        self.layout_ps = []
        if not app_context.pinned_tk:
            return

        for p, (i, j) in enumerate(self.kanban_ij):
            is_match = True
            for c, obj in self.filters.items():
                if isinstance(obj, re.Pattern):
                    t, pat = obj.pattern, obj
                else:
                    t, pat = obj, None
                data = str(self._get_data(c, i, j))
                # including or match
                if not (t.lower() in data.lower() or (pat and pat.search(data, re.IGNORECASE))):
                    is_match = False
            if is_match:
                self.layout_ps.append(p)

        self._apply_sort()

    def _apply_sort(self) -> None:
        if not self.layout_ps:
            return

        column, order = self.sort_args
        self.layout_ps.sort(key=lambda p: str(self._get_data(column, *self.kanban_ij[p])).lower().strip(), 
                            reverse=(order == Qt.SortOrder.DescendingOrder))

    # ---------- helpers ----------

    def _get_data(self, col: int, i: int, j: int) -> Any:
        if col == 0:
            stat = app_context.pinned_tk.album_kanbans[i].track_file_stats[j]
            size = "{:.2f} MiB".format(stat.st_size / 1024 / 1024) if stat else ""
            return size
        elif col == 1:
            return app_context.pinned_tk.album_kanbans[i].album.tracks[j].title
        elif col == 2:
            return app_context.pinned_tk.album_kanbans[i].album.tracks[j].artist
        elif col == 3:
            return app_context.pinned_tk.album_kanbans[i].album.album
        elif col == 4:
            return app_context.pinned_tk.album_kanbans[i].album.date
        elif col == 5:
            return app_context.pinned_tk.album_kanbans[i].album.tracks[j].mark


class PlayTableView(QTableView):

    def setup_event(self) -> None:
        # item_model event
        self.item_model.layoutChanged.connect(lambda: self.hightlight_row(0))
        self.item_model.modelReset.connect(lambda: self.hightlight_row(0))
        # self event
        self.item_model.dataChanged.connect(app_context.timer_save_pinned_tk_mdf.start)

    def setup_context_menu(self) -> None:
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        self.addAction(g_i18n.UI_20260101_112232, lambda: self.mark_row([], TrackMark.LISTENED, replace=True))
        self.addAction(g_i18n.UI_20260101_112233, lambda: self.mark_row([], TrackMark.FAVOURITE, replace=True))
        self.addAction(g_i18n.UI_20260101_112234, lambda: self.mark_row([], TrackMark.UNKNOWN, replace=True))
        action = QAction(self)
        action.setSeparator(True)
        self.addAction(action)
        self.addAction(g_i18n.UI_20260101_112235, self._action_open_file)

    def __init__(self, parent: QWidget = None) -> None:
        super().__init__(parent)

        self.item_model = PlayTableItemModel(self)
        self.setModel(self.item_model)

        self.setShowGrid(False)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setEditTriggers(QTableView.EditTrigger.DoubleClicked)
        self.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.setSortingEnabled(True)
        self.setVerticalScrollMode(QTableView.ScrollMode.ScrollPerItem)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        fh = self.fontMetrics().height()

        # vertical header
        header = self.verticalHeader()
        header.setDefaultSectionSize(fh)
        header.setMinimumWidth(fh*1.5)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setSectionsClickable(False)
        header.setFrameShape(QFrame.Shape.NoFrame)

        # horizontal header
        header = self.horizontalHeader()
        column_modes = [QHeaderView.ResizeMode.Fixed, 
                        QHeaderView.ResizeMode.Interactive, QHeaderView.ResizeMode.Interactive, QHeaderView.ResizeMode.Interactive, 
                        QHeaderView.ResizeMode.Fixed, QHeaderView.ResizeMode.Fixed]
        [header.setSectionResizeMode(i, m) for i, m in enumerate(column_modes)]

        self.setup_event()
        self.setup_context_menu()

    def hightlight_row(self, row: Optional[int]) -> None:
        """
        Select and scroll to the row.
        """
        if row is None:
            return
        
        self.clearSelection()
        
        if not (0 <= row < self.item_model.rowCount()):
            return
        
        self.selectRow(row)
        ix = self.item_model.createIndex(row, 1)
        self.setCurrentIndex(ix)
        self.scrollTo(ix, QTableView.ScrollHint.PositionAtCenter)

    def next_row_of_selected(self) -> Optional[int]:
        """
        The next row of the currently selected row.
        """
        ixs = self.selectedIndexes()
        if not ixs:
            return

        ix = ixs[-1]
        next_row_ix = ix.siblingAtRow(ix.row() + 1)

        return next_row_ix.row() if next_row_ix.isValid() else None

    def mark_row(self, rows: list[int] = [], mark: TrackMark = TrackMark.UNKNOWN, replace: bool = False) -> None:
        """
        Mark track of the specified row.
        """
        if not app_context.pinned_tk:
            return

        if rows:
            model_indexs = [self.item_model.createIndex(r, 5) for r in rows]
        else:
            model_indexs = list(ix for ix in self.selectedIndexes() if ix.column() == 5)

        for ix in model_indexs:
            if int(self.item_model.data(ix, Qt.ItemDataRole.EditRole)) != TrackMark.UNKNOWN and not replace:
                continue
            self.item_model.setData(ix, mark, Qt.ItemDataRole.EditRole)

    # ----------override ----------

    def resizeEvent(self, event: QResizeEvent) -> None:
        # set column width
        fh = self.fontMetrics().height()
        column_widths = [fh*5, 0, fh*18, fh*20, fh*5, fh*2.5]
        [w and self.setColumnWidth(i, w) for i, w in enumerate(column_widths)]
        # Title column occupy the remaining width
        self.setColumnWidth(1, self.width() - sum(column_widths) - self.verticalHeader().width() - self.verticalScrollBar().width() - 1)
        return super().resizeEvent(event)

    # ---------- event callbacks ----------

    def _action_open_file(self) -> None:
        if not app_context.pinned_tk:
            return

        ixs = self.selectedIndexes()
        if not ixs:
            return

        row = ixs[0].row()
        p = self.item_model.layout_ps[row]
        i, j = self.item_model.kanban_ij[p]

        if app_context.pinned_tk.album_kanbans[i].track_resource_states[j] == ResourceState.MISSING:
            return

        if os.path.isfile(app_context.pinned_tk.album_kanbans[i].album_archive):
            open_in_explorer(app_context.pinned_tk.album_kanbans[i].album_archive)
        else:
            open_in_explorer(os.path.join(*app_context.pinned_tk.album_kanbans[i].track_paths[j]))


