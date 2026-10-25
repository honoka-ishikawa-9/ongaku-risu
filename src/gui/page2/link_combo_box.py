import webbrowser
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QWidget, QComboBox

from src.core.i18n import g_i18n
from src.gui.app_context import app_context


class LinkComboBox(QComboBox):

    def setup_event(self) -> None:
        app_context.pinned_ak_changed.connect(self._on_current_ak_changed)
        self.activated.connect(self._on_activated)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        # editable to create QlineEdit
        self.setEditable(True)
        self.lineEdit().clear()

        view = self.view()
        view.setTextElideMode(Qt.TextElideMode.ElideRight)

        view.setMouseTracking(False)
        self.setMouseTracking(False)

        self.setup_event()

    # ----------override ----------

    def wheelEvent(self, e: QWheelEvent) -> None:
        # disable mouse wheel selection
        return None
    
    # ---------- event callbacks ----------

    def _on_current_ak_changed(self) -> None:
        ak = app_context.pinned_ak
        links = ak.album.links if ak else []
        self.clear()

        if not links:
            return

        self.addItems(links)
        self.lineEdit().clear()
        if len(links) == 1:
            self.lineEdit().setPlaceholderText(links[0])
        else:
            self.lineEdit().setPlaceholderText(g_i18n.UI_20251231_180009.format(len(links)))

    def _on_activated(self, index: int) -> None:
        ak = app_context.pinned_ak
        if not ak:
            return
        webbrowser.open(ak.album.links[index])
        self.lineEdit().clear()

