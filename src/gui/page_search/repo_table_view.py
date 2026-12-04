import re
from pathlib import Path
from typing import Any, Optional, Union

from PySide6.QtCore import QRect, QModelIndex, Qt, QObject, QSize, QPersistentModelIndex
from PySide6.QtGui import QPainter, QFont, QFontMetrics
from PySide6.QtWidgets import (QFrame, QStyledItemDelegate, QWidget, QStyleOptionViewItem, QTableView,
                               QHeaderView, QStyle)

from src.core.i18n import g_i18n
from src.gui.app_context import app_context
from src.gui.color_theme import current_theme
from src.gui.components.custom_table_item_model import CustomTableItemModel


class RepoTableItemModel(CustomTableItemModel):

    def setup_event(self) -> None:
        app_context.mdf_repo_info_changed.connect(self._filter_timer.start)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)

        self.headers: list[str] = [g_i18n.UI_20261203_113500, g_i18n.UI_20261203_113501, 
                                   g_i18n.UI_20261203_113502, g_i18n.UI_20261203_113503]

        self.setup_event()

    def reset_model(self) -> None:
        self.beginResetModel()

        # sort by Update Time column by default
        self.sort_args = (3, Qt.SortOrder.AscendingOrder)
        # no filter by default
        self.filters = {}

        self.layout_ps = list(range(len(app_context.mdf_repo_info)))

        self.endResetModel()

    # ---------- override ----------

    def data(self, index: Union[QModelIndex, QPersistentModelIndex], role: Optional[Qt.ItemDataRole] = None) -> Any:
        row, col = index.row(), index.column()

        if not index.isValid() or row >= len(self.layout_ps) or col >= len(self.headers):
            return None

        if role == Qt.ItemDataRole.TextAlignmentRole:
            return Qt.AlignmentFlag.AlignCenter if col == 1 else Qt.AlignmentFlag.AlignLeft

        p = self.layout_ps[row]

        if role in [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole]:
            return self._get_data(col, p)

        return None

    def headerData(self, section: int, orientation: Qt.Orientation,
                   role: Qt.ItemDataRole = Qt.ItemDataRole.DisplayRole) -> Any:
        if role == Qt.ItemDataRole.TextAlignmentRole and orientation == Qt.Orientation.Vertical:
            return Qt.AlignmentFlag.AlignLeft

        return super().headerData(section, orientation, role)

    def flags(self, index: Union[QModelIndex, QPersistentModelIndex]) -> Qt.ItemFlag:
        return (Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)

    def _apply_filters(self) -> None:
        info = app_context.mdf_repo_info
        self.layout_ps = []
        if not info:
            return

        for p in range(len(info)):
            is_match = True
            for c, obj in self.filters.items():
                if isinstance(obj, re.Pattern):
                    t, pat = obj.pattern, obj
                else:
                    t, pat = obj, None
                data = self._get_sort_data(c, p)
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
        info = app_context.mdf_repo_info
        if col == 0:
            return (Path(info[p][0]).stem, info[p][4])
        return str(info[p][col])

    def _get_sort_data(self, col: int, p: int) -> str:
        if col == 0:
            return self._get_data(col, p)[0].lower().strip()
        return self._get_data(col, p).lower().strip()


class NameDescriptionItemDelegate(QStyledItemDelegate):

    # ----------override ----------

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: Union[QModelIndex, QPersistentModelIndex]) -> None:
        # draw background
        if option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())

        painter.save()

        # draw foreground
        name, description = index.data(Qt.ItemDataRole.DisplayRole)
        description = " "*6 + description

        rect: QRect = option.rect
        width: int = rect.width()
        font: QFont = option.font
        fh = QFontMetrics(font).height()

        name_rect = QRect(rect.left(), rect.top()+fh//4, rect.width(),
                          self._get_content_height(font, width, name))
        painter.drawText(name_rect, name)

        description_rect = QRect(rect.left(), name_rect.bottom()+fh//4, rect.width(),
                                 self._get_content_height(font, width, description))
        painter.setPen(current_theme.LISTENED_FOREGROUND_COLOR)
        # smaller point size
        font.setPointSize(font.pointSize() - 1)
        painter.setFont(font)
        painter.drawText(description_rect, description)

        painter.restore()

    def sizeHint(self, option: QStyleOptionViewItem, index: Union[QModelIndex, QPersistentModelIndex]) -> QSize:
        name, description = index.data(Qt.ItemDataRole.DisplayRole)
        description = " "*6 + description
        font: QFont = option.font
        fh = QFontMetrics(font).height()
        width: int = option.rect.width()
        height = (self._get_content_height(font, width, name) + self._get_content_height(font, width, description)
                  + fh//2)
        return QSize(width, height)

    # ---------- helpers ----------

    @staticmethod
    def _get_content_height(font: QFont, width: int, text: str) -> int:
        metrics = QFontMetrics(font)
        height = metrics.boundingRect(QRect(0, 0, width, 0), Qt.TextFlag.TextWordWrap, text).height()
        return height


class RepoTableView(QTableView):

    def setup_context_menu(self) -> None:
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        self.addAction(g_i18n.UI_20261203_113504, self._action_download_mdf)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.item_model = RepoTableItemModel()
        self.setModel(self.item_model)
        self.setItemDelegateForColumn(0, NameDescriptionItemDelegate(self))
        self.item_model.reset_model()

        self.setShowGrid(False)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSortingEnabled(True)
        self.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.setVerticalScrollMode(QTableView.ScrollMode.ScrollPerItem)

        fh = self.fontMetrics().height()

        # vertical header
        header = self.verticalHeader()
        # set ResizeToContents to call ItemDelegate sizeHint method
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setFrameShape(QFrame.Shape.NoFrame)

        # horizontal header
        header = self.horizontalHeader()
        column_size = [0, fh*3, fh*9, fh*10]
        [self.setColumnWidth(i, w) for i, w in enumerate(column_size) if w]
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        [header.setSectionResizeMode(i, QHeaderView.ResizeMode.Fixed) for i in (1,2,3)]

        self.setup_context_menu()

    def get_selected_ps(self) -> list[int]:
        """
        Get data pointers corresponding to the selected line.
        """
        rows = list(sorted(set(i.row() for i in self.selectedIndexes())))
        ps = [self.item_model.layout_ps[r] for r in rows]
        return ps

    # ---------- event callbacks ----------

    def _action_download_mdf(self) -> None:
        pass


