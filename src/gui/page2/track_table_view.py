import json
import pyperclip
from typing import Any, Optional, Union

from PySide6.QtCore import QRect, QModelIndex, Qt, QObject, Signal, QMimeData, QSize, QPersistentModelIndex
from PySide6.QtGui import QPainter, QDragEnterEvent, QDropEvent, QFont, QFontMetrics, QBrush, QAction
from PySide6.QtWidgets import (QFrame, QStyledItemDelegate, QWidget, QStyleOptionViewItem, QTableView,
                               QHeaderView, QAbstractItemView, QStyle)

from src.core.basemodels import TrackMark
from src.core.i18n import g_i18n
from src.core.storage import track_stemnames
from src.gui.color_theme import current_theme
from src.gui.app_context import app_context
from src.gui.components.custom_table_item_model import CustomTableItemModel
from src.gui.page2.album_table_view import AlbumStateItemDelegate


class TrackTableItemModel(CustomTableItemModel):

    _LISTENED_BACKGROUND_QBRUSHES = QBrush(current_theme.LISTENED_BACKGROUND_COLOR)
    _LISTENED_FOREGROUND_QBRUSHES = QBrush(current_theme.LISTENED_FOREGROUND_COLOR)

    def setup_event(self) -> None:
        app_context.pinned_ak_changed.connect(self.reset_model)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)

        self.headers: list[str] = ["S", g_i18n.UI_20260403_082700]

        self.setup_event()

    def reset_model(self) -> None:
        self.beginResetModel()

        # sort by State column by default
        self.sort_args = (0, Qt.SortOrder.AscendingOrder)
        # no filter by default
        self.filters = {}

        ak = app_context.pinned_ak
        self.layout_ps = list(range(len(ak.album.tracks))) if ak else []

        self.endResetModel()

    # ---------- override ----------

    def data(self, index: Union[QModelIndex, QPersistentModelIndex], role: Optional[Qt.ItemDataRole] = None) -> Any:
        row, col = index.row(), index.column()

        if not index.isValid() or row >= len(self.layout_ps) or col >= len(self.headers):
            return None

        p = self.layout_ps[row]
        ak = app_context.pinned_ak

        if app_context.render_mark and ak.album.tracks[p].mark != TrackMark.UNKNOWN:
            if role == Qt.ItemDataRole.ForegroundRole:
                return self._LISTENED_FOREGROUND_QBRUSHES
            elif role == Qt.ItemDataRole.BackgroundRole:
                return self._LISTENED_BACKGROUND_QBRUSHES

        if role in [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole]:
            return self._get_data(col, p)

        return None

    def headerData(self, section: int, orientation: Qt.Orientation,
                   role: Qt.ItemDataRole = Qt.ItemDataRole.DisplayRole) -> Any:

        if role == Qt.ItemDataRole.TextAlignmentRole and orientation == Qt.Orientation.Vertical:
            return Qt.AlignmentFlag.AlignLeft

        p = self.layout_ps[section]
        ak = app_context.pinned_ak

        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Vertical:
            if ak.album.tracks[p].mark == TrackMark.FAVOURITE:
                return f"🤍"

        return super().headerData(section, orientation, role)

    def flags(self, index: Union[QModelIndex, QPersistentModelIndex]) -> Qt.ItemFlag:
        if index.column() == 0:
            return Qt.ItemFlag.NoItemFlags

        return (Qt.ItemFlag.ItemIsEditable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
                | Qt.ItemFlag.ItemIsDropEnabled)
    
    def setData(self, index: Union[QModelIndex, QPersistentModelIndex], value: Any, role: Qt.ItemDataRole = Qt.ItemDataRole.EditRole) -> bool:
        row, col = index.row(), index.column()

        if not index.isValid() or row >= len(self.layout_ps) or col >= len(self.headers):
            return False

        if role != Qt.ItemDataRole.EditRole:
            return False
        
        if col != 1:
            return False

        value = tuple(json.loads(str(value)))

        p = self.layout_ps[row]
        ak = app_context.pinned_ak

        old_hash = hash(ak.album)

        ak.album.tracks[p].tracknumber = value[0]
        ak.album.tracks[p].title = value[1]
        ak.album.tracks[p].artist = value[2]

        if old_hash == hash(ak.album):
            return False

        ak.clear_cache()
        self.dataChanged.emit(index.siblingAtRow(0), index, [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole])
        return True

    def supportedDropActions(self) -> Qt.DropAction:
        return Qt.DropAction.CopyAction | Qt.DropAction.MoveAction

    def canDropMimeData(self, data: QMimeData, action: Qt.DropAction, row: int, column: int, parent: Union[QModelIndex, QPersistentModelIndex]) \
            -> bool:
        return True

    # ---------- helpers ----------

    def _get_data(self, col: int, p: int) -> Any:
        ms = 0b111110
        ak = app_context.pinned_ak

        if col == 0:
            return (ak.track_resource_states[p], 
                    ms | bool(ak.album.tracks[p].artist))
        elif col == 1:
            return (ak.album.tracks[p].tracknumber,
                    ak.album.tracks[p].title, 
                    ak.album.tracks[p].artist)


class TrackTitleItemDelegate(QStyledItemDelegate):

    # ----------override ----------

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: Union[QModelIndex, QPersistentModelIndex]) -> None:
        # draw background
        if option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())
        elif (bg := index.data(Qt.ItemDataRole.BackgroundRole)):
            painter.fillRect(option.rect, QBrush(bg))

        painter.save()

        # draw foreground
        if fg:= index.data(Qt.ItemDataRole.ForegroundRole):
            painter.setPen(fg.color())

        tn, title, artist = index.data(Qt.ItemDataRole.DisplayRole)
        artist = " "*6 + artist

        rect: QRect = option.rect
        width: int = rect.width()
        font: QFont = option.font
        fh = QFontMetrics(font).height()

        title_rect = QRect(rect.left(), rect.top()+fh//4, rect.width(),
                           self._get_content_height(font, width, title))
        painter.drawText(title_rect, title)

        artist_rect = QRect(rect.left(), title_rect.bottom()+fh//4, rect.width(),
                            self._get_content_height(font, width, artist))
        painter.setPen(current_theme.LISTENED_FOREGROUND_COLOR)
        # smaller point size
        font.setPointSize(font.pointSize() - 1)
        painter.setFont(font)
        painter.drawText(artist_rect, artist)

        painter.restore()

    def sizeHint(self, option: QStyleOptionViewItem, index: Union[QModelIndex, QPersistentModelIndex]) -> QSize:
        tn, title, artist = index.data(Qt.ItemDataRole.DisplayRole)
        artist = " "*6 + artist
        font: QFont = option.font
        fh = QFontMetrics(font).height()
        width: int = option.rect.width()
        height = (self._get_content_height(font, width, title) + self._get_content_height(font, width, artist)
                  + fh//2)
        return QSize(width, height)

    def setEditorData(self, editor: QWidget, index: Union[QModelIndex, QPersistentModelIndex]) -> None:
        # json format as editor data
        editor.setText(json.dumps(index.data(Qt.ItemDataRole.DisplayRole), ensure_ascii=False))

    # ---------- helpers ----------

    @staticmethod
    def _get_content_height(font: QFont, width: int, text: str) -> int:
        metrics = QFontMetrics(font)
        height = metrics.boundingRect(QRect(0, 0, width, 0), Qt.TextFlag.TextWordWrap, text).height()
        return height


class TrackTableView(QTableView):

    paths_dropped = Signal(list)

    def setup_event(self) -> None:
        self.item_model.dataChanged.connect(app_context.timer_save_pinned_tk_mdf.start)

    def setup_context_menu(self) -> None:
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        action = QAction(g_i18n.UI_20260101_112231, self)
        action.triggered.connect(self._action_copy_stemnames)
        self.addAction(action)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.item_model = TrackTableItemModel()
        self.setModel(self.item_model)
        self.setItemDelegateForColumn(0, AlbumStateItemDelegate(self))
        self.setItemDelegateForColumn(1, TrackTitleItemDelegate(self))

        self.setShowGrid(False)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setEditTriggers(QTableView.EditTrigger.DoubleClicked)
        self.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.setVerticalScrollMode(QTableView.ScrollMode.ScrollPerItem)
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DropOnly)
        self.setDropIndicatorShown(True)

        fh = self.fontMetrics().height()

        # vertical header
        header = self.verticalHeader()
        header.setSectionsClickable(False)
        # set ResizeToContents to call ItemDelegate sizeHint method
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setFrameShape(QFrame.Shape.NoFrame)

        # horizontal header
        header = self.horizontalHeader()
        column_size = [fh*1.5, 0]
        [self.setColumnWidth(i, w) for i, w in enumerate(column_size)]
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionsClickable(False)

        self.setup_event()
        self.setup_context_menu()

    def get_selected_ps(self) -> list[int]:
        """
        Get date pointers corresponding to the selected line.
        """
        rows = list(sorted(set(i.row() for i in self.selectedIndexes())))
        ps = [self.item_model.layout_ps[r] for r in rows]
        return ps

    # ----------override ----------

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        self.activateWindow()
        event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = [u.toLocalFile() for u in event.mimeData().urls()]
        self.paths_dropped.emit(paths)
        event.acceptProposedAction()

    # ---------- event callbacks ----------

    def _action_copy_stemnames(self) -> None:
        ak = app_context.pinned_ak
        if not ak:
            return

        ps = self.get_selected_ps()
        stemnames = track_stemnames(ak.album)
        text = "\n".join(stemnames[p] for p in ps)
        pyperclip.copy(text)
