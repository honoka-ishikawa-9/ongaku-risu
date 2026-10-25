import re
from typing import Any, Union, Optional

from PySide6.QtCore import (QModelIndex, Qt, QAbstractItemModel, QObject, QTimer, 
                            QPersistentModelIndex)


class CustomTableItemModel(QAbstractItemModel):

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)

        self.headers: list[str] = []
        """Table headers."""

        self.layout_ps: list[int] = []
        """The pointers corresponding to each row in the table."""

        self.sort_args: tuple[int, Qt.SortOrder] = (0, Qt.SortOrder.AscendingOrder)
        """Sorting order for column X in the table."""

        self.filters: dict[int, Union[str, re.Pattern]] = {}
        """Filter re pattern corresponding to each column in the table."""

        # debounce timer
        self._filter_timer = QTimer(self)
        self._filter_timer.setSingleShot(True)
        self._filter_timer.setInterval(500)
        self._filter_timer.timeout.connect(lambda: [self.layoutAboutToBeChanged.emit(), 
                                                    self._apply_filters(), 
                                                    self.layoutChanged.emit()])

    def set_filter(self, column: int, text: str) -> None:
        if text:
            try:
                self.filters[column] = re.compile(text)
            except Exception:
                self.filters[column] = text
        else:
            self.filters.pop(column, None)

        self._filter_timer.start()

    # ---------- override ----------

    # read-only access

    def index(self, row: int, column: int, 
              parent: Union[QModelIndex, QPersistentModelIndex] = QModelIndex()) -> QModelIndex:
        # when parent is invalid, it point to root item
        if not parent.isValid() and row < len(self.layout_ps):
            return self.createIndex(row, column)
        return QModelIndex()

    def parent(self, child: Union[QModelIndex, QPersistentModelIndex]) -> QModelIndex:
        return QModelIndex()

    def rowCount(self, parent: Union[QModelIndex, QPersistentModelIndex] = QModelIndex()) -> int:
        if not parent.isValid():
            return len(self.layout_ps)
        return 0

    def columnCount(self, parent: Union[QModelIndex, QPersistentModelIndex] = QModelIndex()) -> int:
        return len(self.headers)

    def data(self, index: Union[QModelIndex, QPersistentModelIndex], role: Optional[Qt.ItemDataRole] = None) -> Any:
        raise NotImplementedError()

    # header

    def headerData(self, section: int, orientation: Qt.Orientation,
                   role: Qt.ItemDataRole = Qt.ItemDataRole.DisplayRole) -> Any:
        # only accept DisplayRole
        if role != Qt.ItemDataRole.DisplayRole:
            return

        # vertical header
        if orientation == Qt.Orientation.Vertical:
            return section + 1

        return self.headers[section] if section < len(self.headers) else None

    # editable

    def flags(self, index: Union[QModelIndex, QPersistentModelIndex]) -> Qt.ItemFlag:
        if not index.isValid():
            return Qt.ItemFlag.ItemIsEnabled

        # basic item flags
        return Qt.ItemFlag.ItemIsEditable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable

    def setData(self, index: Union[QModelIndex, QPersistentModelIndex], value: Any, 
                role: Qt.ItemDataRole = Qt.ItemDataRole.EditRole) -> bool:
        # editing failed
        return False

    # sort

    def sort(self, column: int, order: Qt.SortOrder = Qt.SortOrder.AscendingOrder) -> None:
        # save sort arguments
        self.sort_args = (column, order)

        # Declare that the layout is changed, but the data is still valid
        self.layoutAboutToBeChanged.emit()
        self._apply_sort()
        self.layoutChanged.emit()

    # ---------- helpers ----------

    def _apply_sort(self) -> None:
        raise NotImplementedError()

    def _apply_filters(self) -> None:
        raise NotImplementedError()


