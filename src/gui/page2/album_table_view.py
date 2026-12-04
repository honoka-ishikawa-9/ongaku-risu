import os
import re
import webbrowser
from PySide6.QtCore import QRect, QModelIndex, Qt, QObject, Signal, QMimeData, QPersistentModelIndex
from PySide6.QtGui import QPainter, QDragEnterEvent, QDropEvent, QAction, QPainterPath, QBrush, QFont
from PySide6.QtWidgets import (QFrame, QStyledItemDelegate, QWidget, QStyleOptionViewItem, QTableView, QHeaderView,
                               QAbstractItemView, QStyle, QApplication)
from typing import Any, Optional, Union
from urllib.parse import quote

from src.core.basemodels import TrackMark
from src.core.i18n import g_i18n
from src.core.kanban import ResourceState, MetadataState
from src.core.settings import g_settings
from src.core.storage import dump_albums_to_toml
from src.external import open_in_explorer
from src.gui.app_context import app_context
from src.gui.color_theme import current_theme
from src.gui.components.custom_table_item_model import CustomTableItemModel
from src.gui.main_window_notify import show_question_long_msg


class AlbumTableItemModel(CustomTableItemModel):

    _LISTENED_BACKGROUND_QBRUSHES = QBrush(current_theme.LISTENED_BACKGROUND_COLOR)
    _LISTENED_FOREGROUND_QBRUSHES = QBrush(current_theme.LISTENED_FOREGROUND_COLOR)

    def setup_event(self) -> None:
        app_context.pinned_tk_changed.connect(self.reset_model)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)

        self.headers: list[str] = ["S", g_i18n.UI_20260101_112207, g_i18n.UI_20260101_112208, g_i18n.UI_20260101_112209]

        self.setup_event()

    def reset_model(self) -> None:
        self.beginResetModel()

        # sort by State column by default
        self.sort_args = (0, Qt.SortOrder.DescendingOrder)
        # no filter by default
        self.filters = {}

        self._apply_filters()

        self.endResetModel()

    # ---------- override ----------

    def data(self, index: Union[QModelIndex, QPersistentModelIndex], role: Optional[Qt.ItemDataRole] = None) -> Any:
        row, col = index.row(), index.column()

        if not index.isValid() or row >= len(self.layout_ps) or col >= len(self.headers):
            return None

        p = self.layout_ps[row]
        tk = app_context.pinned_tk

        if role == Qt.ItemDataRole.ForegroundRole and g_settings.ui_render_mark:
            if all(t.mark != TrackMark.UNKNOWN for t in tk.album_kanbans[p].album.tracks):
                return self._LISTENED_FOREGROUND_QBRUSHES

        if role == Qt.ItemDataRole.BackgroundRole and g_settings.ui_render_mark:
            if all(t.mark != TrackMark.UNKNOWN for t in tk.album_kanbans[p].album.tracks):
                return self._LISTENED_BACKGROUND_QBRUSHES

        if role in [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole]:
            return self._get_data(col, p)

        return None

    def headerData(self, section: int, orientation: Qt.Orientation,
                   role: Qt.ItemDataRole = Qt.ItemDataRole.DisplayRole) -> Any:
        if section >= len(self.layout_ps) :
            return

        if role == Qt.ItemDataRole.TextAlignmentRole and orientation == Qt.Orientation.Vertical:
            return Qt.AlignmentFlag.AlignLeft

        p = self.layout_ps[section]
        tk = app_context.pinned_tk

        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Vertical:
            if tk.album_kanbans[p].is_favourite:
                if not MetadataState.COVER_EXIST in tk.album_kanbans[p].metadata_state:
                    return "🔍"
                return "🤍"

        return super().headerData(section, orientation, role)

    def flags(self, index: Union[QModelIndex, QPersistentModelIndex]) -> Qt.ItemFlag:
        if index.column() == 0:
            return Qt.ItemFlag.NoItemFlags
        
        return (Qt.ItemFlag.ItemIsEditable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)

    def setData(self, index: Union[QModelIndex, QPersistentModelIndex], value: Any, role: Qt.ItemDataRole = Qt.ItemDataRole.EditRole) -> bool:
        row, col = index.row(), index.column()

        if not index.isValid() or row >= len(self.layout_ps) or col >= len(self.headers):
            return False

        if role != Qt.ItemDataRole.EditRole:
            return False

        value = str(value)

        p = self.layout_ps[row]
        tk = app_context.pinned_tk

        old_hash = hash(tk.album_kanbans[p].album)

        if col == 1:
            tk.album_kanbans[p].album.album = value
        if col == 2:
            tk.album_kanbans[p].album.catalognumber = value
        if col == 3:
            tk.album_kanbans[p].album.date = value

        if old_hash == hash(tk.album_kanbans[p].album):
            return False

        tk.album_kanbans[p].clear_cache()
        self.dataChanged.emit(index.siblingAtColumn(0), index, [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole])
        return True

    def set_filter(self, column: int, text: str) -> None:
        if not app_context.pinned_tk:
            return
        super().set_filter(column, text)

    def _apply_filters(self) -> None:
        tk = app_context.pinned_tk
        self.layout_ps = []
        if not tk:
            return
        
        for p in range(len(tk.album_kanbans)):
            is_match = True
            for c, obj in self.filters.items():
                if isinstance(obj, re.Pattern):
                    t, pat = obj.pattern, obj
                else:
                    t, pat = obj, None
                data = self._get_data(c, p)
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
        self.layout_ps.sort(key=lambda p: self._get_sort_data(column, p), reverse=(order == Qt.SortOrder.DescendingOrder))

    # ---------- helpers ----------

    def _get_data(self, col: int, p: int) -> Any:
        tk = app_context.pinned_tk
        if col == 0:
            return (tk.album_kanbans[p].resource_state, 
                    tk.album_kanbans[p].metadata_state)
        elif col == 1:
            return tk.album_kanbans[p].album.album
        elif col == 2:
            return tk.album_kanbans[p].album.catalognumber
        elif col == 3:
            return tk.album_kanbans[p].album.date
        # track titles join text for filter
        elif col == 100:
            return "|".join(t.title for t in tk.album_kanbans[p].album.tracks)

    def _get_sort_data(self, col: int, p: int) -> str:
        if col == 0:
            return self._get_data(col, p)
        return self._get_data(col, p).lower().strip()


class AlbumStateItemDelegate(QStyledItemDelegate):
    """
    Draw different colors according to `ResourceState`, 
    and draw sectors with different central angles according to `MetadataState`.
    """

    _RESOURCE_STATE_COLORS = {
        ResourceState.LOSSLESS: current_theme.LOSSLESS_COLOR,
        ResourceState.LOSSY: current_theme.LOSSY_COLOR,
        ResourceState.PARTIAL: current_theme.PARTIAL_COLOR,
        ResourceState.MISSING: current_theme.MISSING_COLOR,
    }

    # ----------override ----------

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: Union[QModelIndex, QPersistentModelIndex]) -> None:
        # draw background
        if option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())
        elif (bg := index.data(Qt.ItemDataRole.BackgroundRole)):
            painter.fillRect(option.rect, QBrush(bg))

        painter.save()
        rs, ms = index.data(Qt.ItemDataRole.DisplayRole)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._RESOURCE_STATE_COLORS[rs])
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        
        rect: QRect = option.rect
        center = rect.center()

        radius = min(rect.width(), rect.height()) / 2 - 0.5
        
        diameter = radius * 2
        left, top = center.x() - radius, center.y() - radius

        path = QPainterPath()
        path.moveTo(center)

        # 360 degrees are divided equally to five metadata states
        # rotate clockwise from directly below
        ms = ms & ~MetadataState.COVER_EXIST
        path.arcTo(left, top, diameter, diameter, 252, -(bin(ms).count("1")*72))
        path.lineTo(center)

        path.closeSubpath()

        painter.drawPath(path)
        painter.restore()


class AlbumTableView(QTableView):

    def setup_event(self) -> None:
        # item_model event
        self.item_model.layoutChanged.connect(lambda: self.hightlight_row(0))
        self.item_model.modelReset.connect(lambda: self.hightlight_row(0))
        # self event
        self.selectionModel().selectionChanged.connect(self._on_selection_changed)
        self.item_model.dataChanged.connect(app_context.timer_save_pinned_tk_mdf.start)

    def setup_context_menu(self) -> None:
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        self.addAction(g_i18n.UI_20260101_112228, self._action_locate_album)
        self.addAction(g_i18n.UI_20260101_112229, self._action_search_covers)
        self.addAction(g_i18n.UI_20260101_115896, self._mark_album_listened)
        action = QAction(self)
        action.setSeparator(True)
        self.addAction(action)
        self.addAction(g_i18n.UI_20260101_112227, self._action_delete_albums)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.item_model = AlbumTableItemModel(self)
        self.setModel(self.item_model)
        self.setItemDelegateForColumn(0, AlbumStateItemDelegate(self))

        self.setShowGrid(False)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setEditTriggers(QTableView.EditTrigger.DoubleClicked)
        self.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.setSortingEnabled(True)
        self.setVerticalScrollMode(QTableView.ScrollMode.ScrollPerItem)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        fh = self.fontMetrics().height()

        font = self.font()
        font.setPointSize(font.pointSize()+1)
        self.setFont(font)

        # vertical header
        header = self.verticalHeader()
        header.setDefaultSectionSize(fh)
        header.setMinimumWidth(fh*1.5)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setSectionsClickable(False)
        header.setFrameShape(QFrame.Shape.NoFrame)
        
        # horizontal header
        header = self.horizontalHeader()
        column_widths = [fh*1.5, 0, fh*7, fh*6]
        [self.setColumnWidth(i, w) for i, w in enumerate(column_widths) if w]
        column_modes = [QHeaderView.ResizeMode.Fixed if w else QHeaderView.ResizeMode.Stretch for w in column_widths]
        [header.setSectionResizeMode(i, m) for i, m in enumerate(column_modes)]

        self.setup_event()
        self.setup_context_menu()

    def get_selected_ps(self) -> list[int]:
        """
        Get data pointers corresponding to the selected line.
        """
        rows = list(sorted(set(i.row() for i in self.selectedIndexes())))
        ps = [self.item_model.layout_ps[r] for r in rows]
        return ps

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

    # ---------- event callbacks ----------

    def _on_selection_changed(self, *args, **kwargs) -> None:
        ps = self.get_selected_ps()
        if len(ps) != 1:
            return

        app_context.pinned_ak = app_context.pinned_tk.album_kanbans[ps[0]]
        app_context.pinned_ak_p = ps[0]

    def _action_delete_albums(self) -> None:
        tk = app_context.pinned_tk
        if not tk:
            return

        ps = self.get_selected_ps()
        if not ps:
            return

        if not show_question_long_msg(g_i18n.UI_20260404_090301.format(len(ps))):
            return

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        remain_albums = [ak.album for i, ak in enumerate(tk.album_kanbans) if i not in ps]
        dump_albums_to_toml(remain_albums, tk.theme_metadata_file)
        tk.reload()
        QApplication.restoreOverrideCursor()

        app_context.pinned_tk = app_context.pinned_tk

    def _action_locate_album(self) -> None:
        tk = app_context.pinned_tk
        if not tk:
            return

        ps = self.get_selected_ps()
        if not ps:
            return

        p = ps[0]
        if os.path.isfile(tk.album_kanbans[p].album_archive):
            open_in_explorer(tk.album_kanbans[p].album_archive)
        else:
            open_in_explorer(tk.album_kanbans[p].album_dir)

    def _action_search_covers(self) -> None:
        tk = app_context.pinned_tk
        if not tk:
            return

        ps = self.get_selected_ps()
        if not ps:
            return

        sources = g_settings.cov_sources
        country = g_settings.cov_country

        for p in ps:
            album = quote(tk.album_kanbans[p].album.album)
            url = f"https://www.google.com/search?q={album}&udm=2"
            webbrowser.open(url)
            url = f"https://covers.musichoarders.xyz/?sources={sources}&country={country}&album={album}"
            webbrowser.open(url)

    def _mark_album_listened(self) -> None:
        tk = app_context.pinned_tk
        if not tk:
            return

        ps = self.get_selected_ps()
        if not ps:
            return

        for p in ps:
            ak = tk.album_kanbans[p]
            for t in ak.album.tracks:
                if t.mark == TrackMark.UNKNOWN:
                    t.mark = TrackMark.LISTENED
            ak.clear_cache()

        self.viewport().update()

