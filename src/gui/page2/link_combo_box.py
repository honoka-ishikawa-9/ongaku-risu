import webbrowser
from typing import Optional

from PySide6.QtCore import (Qt, Signal)
from PySide6.QtGui import (QWheelEvent, )
from PySide6.QtWidgets import (QWidget, QComboBox, )

from src.core.i18n import g_i18n
from src.core.kanban import AlbumKanban


class LinkComboBox(QComboBox):

    link_added = Signal()

    def __init__(self, parent: QWidget = None) -> None:
        super().__init__(parent)

        self.album_kanban: Optional[AlbumKanban] = None

        # 设置默认文本
        self.setEditable(True)
        self.lineEdit().clear()

        # 设置文本省略模式
        view = self.view()
        view.setTextElideMode(Qt.TextElideMode.ElideRight)

        # 取消监听 鼠标移动
        view.setMouseTracking(False)
        self.setMouseTracking(False)

        self.activated.connect(self._on_activated)

    def set_album_kanban(self, album_kanban: AlbumKanban | None) -> None:
        self.album_kanban = album_kanban
        self._set_items()

    # ---------- event override ----------

    def wheelEvent(self, e: QWheelEvent) -> None:
        # 禁用鼠标滚轮选择
        return None
    
    # ---------- helpers ----------

    def _set_items(self) -> None:
        links = self.album_kanban.album.links
        self.clear()
        self.addItems(links)
        self.lineEdit().clear()
        if len(links) == 1:
            self.lineEdit().setPlaceholderText(links[0])
        else:
            self.lineEdit().setPlaceholderText(g_i18n.UI_20251231_180009.format(len(links)))

    # ---------- event callbacks ----------

    def _on_activated(self, index: int) -> None:
        webbrowser.open(self.album_kanban.album.links[index])
        self.lineEdit().clear()

