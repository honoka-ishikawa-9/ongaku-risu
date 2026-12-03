import operator
import os
import re
from PySide6.QtCore import QRect, QModelIndex, Qt, QObject, QPersistentModelIndex
from PySide6.QtGui import QPainter, QAction, QBrush
from PySide6.QtWidgets import (QFrame, QStyledItemDelegate, QWidget,
                               QStyleOptionViewItem, QTableView, QHeaderView, QAbstractItemView, QStyle, )
from pathlib import Path
from typing import Any, Optional, Union

from src.core.i18n import g_i18n
from src.external import open_in_explorer
from src.gui.app_context import app_context
from src.gui.color_theme import current_theme
from src.gui.components.custom_table_item_model import CustomTableItemModel


class ThemeTableItemModel(CustomTableItemModel):

    def setup_event(self) -> None:
        app_context.kanban_changed.connect(self.reset_model)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)

        self.headers: list[str] = [g_i18n.UI_20260101_112201, g_i18n.UI_20260101_112202, g_i18n.UI_20260101_112203, 
                                   g_i18n.UI_20260101_112204, g_i18n.UI_20260101_112205, g_i18n.UI_20260101_112206]

        self.setup_event()

    def reset_model(self) -> None:
        self.beginResetModel()

        # sort by Start Date column by default
        self.sort_args = (2, Qt.SortOrder.DescendingOrder)
        # no filter by default
        self.filters = {}

        self._apply_filters()

        self.endResetModel()

    def get_row_of_pinned_p(self) -> Optional[int]:
        row = next((r for r, p in enumerate(self.layout_ps) if app_context.pinned_tk_p == p), None)
        return row

    # ---------- override ----------

    def data(self, index: Union[QModelIndex, QPersistentModelIndex], role: Optional[Qt.ItemDataRole] = None) -> Any:
        row, col = index.row(), index.column()

        if not index.isValid() or row >= len(self.layout_ps) or col >= len(self.headers):
            return None

        p = self.layout_ps[row]

        if role == Qt.ItemDataRole.UserRole:
            if col == 1:
                return self._get_sort_data(4, p), self._get_sort_data(5, p)

        if role == Qt.ItemDataRole.TextAlignmentRole:
            if col == 0:
                return Qt.AlignmentFlag.AlignLeft
            if col in (2, 3, 4, 5):
                return Qt.AlignmentFlag.AlignCenter

        if role in [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole]:
            return self._get_data(col, p)

        return None

    def headerData(self, section: int, orientation: Qt.Orientation,
                   role: Qt.ItemDataRole = Qt.ItemDataRole.DisplayRole) -> Any:
        if section >= len(self.layout_ps):
            return

        p = self.layout_ps[section]

        # vertical header playing row
        if orientation == Qt.Orientation.Vertical and self.layout_ps and p == app_context.pinned_tk_p:
            return "📌"

        if orientation == Qt.Orientation.Vertical and not app_context.kanban.theme_kanbans[p].all_marked:
            return "🆕"

        return super().headerData(section, orientation, role)

    def flags(self, index: Union[QModelIndex, QPersistentModelIndex]) -> Qt.ItemFlag:
        # Path column not editable
        if index.column() == 0:
            return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable

        return super().flags(index)

    def set_filter(self, column: int, text: str) -> None:
        if not app_context.kanban:
            return
        super().set_filter(column, text)

    # ---------- helpers ----------

    def _apply_filters(self) -> None:
        self.layout_ps = []
        if not app_context.kanban:
            return

        for p in range(len(app_context.kanban.theme_kanbans)):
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
        # sort by path column first 
        self.layout_ps.sort(key=lambda p: (self._get_sort_data(0, p), self._get_sort_data(column, p)), 
                            reverse=(order == Qt.SortOrder.DescendingOrder))

    # ---------- helpers ----------

    def _get_data(self, col: int, p: int) -> str:
        if col == 0:
            return str(Path(app_context.kanban.theme_kanbans[p].theme_metadata_file).relative_to(app_context.kanban.metadata_dir).parent)
        elif col == 1:
            return app_context.kanban.theme_kanbans[p].theme_name
        elif col == 2:
            return app_context.kanban.theme_kanbans[p].start_date
        elif col == 3:
            return app_context.kanban.theme_kanbans[p].end_date
        elif col == 4:
            return "/".join(map(str, app_context.kanban.theme_kanbans[p].collecting_progress))
        elif col == 5:
            return "/".join(map(str, app_context.kanban.theme_kanbans[p].marking_progress))
        return ""

    def _get_sort_data(self, col: int, p: int) -> str:
        if col == 1:
            return app_context.kanban.theme_kanbans[p].theme_name
        elif col == 4:
            return operator.truediv(*app_context.kanban.theme_kanbans[p].collecting_progress)
        elif col == 5:
            return operator.truediv(*app_context.kanban.theme_kanbans[p].marking_progress)
        return self._get_data(col, p).lower().strip()


class ThemeTableItemDelegate(QStyledItemDelegate):

    # ----------override ----------

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: Union[QModelIndex, QPersistentModelIndex]) -> None:
        rect: QRect = option.rect

        # draw background
        if option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())
        elif (bg := index.data(Qt.ItemDataRole.BackgroundRole)):
            painter.fillRect(option.rect, QBrush(bg))

        # draw progress
        coll_p, mark_p = index.data(Qt.ItemDataRole.UserRole)
        if coll_p == mark_p != 0:
            coll_p -= 0.01
        params = [(coll_p, current_theme.THEME_PROGRESS_COLL_COLOR),
                  (mark_p, current_theme.THEME_PROGRESS_MARK_COLOR)]
        params.sort(key=lambda t: t[0], reverse=True)
        
        for val, color in params:
            w = int(rect.width() * val)
            progress_rect = QRect(rect.left(), rect.top(), w, rect.height())
            painter.fillRect(progress_rect, color)

        # draw text
        text = index.data()
        painter.drawText(option.rect, Qt.AlignmentFlag.AlignLeft, text)


class ThemeTableView(QTableView):

    def setup_event(self) -> None:
        # item_model event
        self.item_model.layoutChanged.connect(lambda: self.hightlight_row(0))
        self.item_model.modelReset.connect(lambda: self.hightlight_row(0))
        # self event
        self.doubleClicked.connect(self._on_double_clicked)

    def setup_context_menu(self) -> None:
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        self.addAction(g_i18n.UI_20260101_112226, self._action_locate_mdf)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.item_model = ThemeTableItemModel(self)
        self.setModel(self.item_model)
        self.setItemDelegateForColumn(1, ThemeTableItemDelegate(self))

        self.setShowGrid(False)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setEditTriggers(QTableView.EditTrigger.DoubleClicked)
        self.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.setSortingEnabled(True)
        self.setVerticalScrollMode(QTableView.ScrollMode.ScrollPerItem)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        # accept drops
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DropOnly)
        self.setDropIndicatorShown(True)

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
        header.setMinimumSectionSize(fh*4)
        header.setMaximumSectionSize(fh*8)
        # ResizeMode of each column
        column_modes = [QHeaderView.ResizeMode.ResizeToContents, 
                        QHeaderView.ResizeMode.Stretch, QHeaderView.ResizeMode.ResizeToContents, QHeaderView.ResizeMode.ResizeToContents, 
                        QHeaderView.ResizeMode.ResizeToContents, QHeaderView.ResizeMode.ResizeToContents]
        [header.setSectionResizeMode(i, m) for i, m in enumerate(column_modes)]

        self.setup_event()
        self.setup_context_menu()

    def get_selected_ps(self) -> list[int]:
        """
        Get data pointers corresponding to the selected line.
        """
        # there are multiple selectedIndexes in a row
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

    def _action_locate_mdf(self) -> None:
        ps = self.get_selected_ps()
        if not ps:
            return

        p = ps[0]
        open_in_explorer(app_context.kanban.theme_kanbans[p].theme_metadata_file)

    def _on_double_clicked(self, index: QModelIndex) -> None:
        ps = self.get_selected_ps()
        if not ps:
            return

        # double clicked on column 0
        if index.column() != 0:
            return

        app_context.pinned_tk = app_context.kanban.theme_kanbans[ps[0]]
        app_context.pinned_tk_p = ps[0]
        # update vertical header
        self.verticalHeader().viewport().update()

