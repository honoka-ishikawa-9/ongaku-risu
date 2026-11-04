"""
GUI Application Runtime Context
"""

from functools import cached_property
from typing import Optional

from PySide6.QtCore import QObject, Signal, QTimer

from src.core.kanban import Kanban, ThemeKanban, AlbumKanban
from src.gui.helpers import with_busy_cursor


class _AppContext(QObject):

    kanban_changed = Signal()
    pinned_tk_changed = Signal()
    pinned_ak_changed = Signal()

    def __init__(self) -> None:
        super().__init__()

        self._kanban: Optional[Kanban] = None
        self._pinned_tk_p: Optional[int] = None
        self._pinned_ak_p: Optional[int] = None

        self.render_mark: bool = True
        """whether to render user's mark data"""

        self.timer_save_pinned_tk_mdf = QTimer(self)
        """timer for pinned `ThemeKanban` `save_metadata_file` method"""

        self.timer_save_pinned_tk_mdf.setSingleShot(True)
        self.timer_save_pinned_tk_mdf.setInterval(8 * 1000)
        self.timer_save_pinned_tk_mdf.timeout.connect(lambda: self.pinned_tk and with_busy_cursor(self.pinned_tk.save_metadata_file)())

    # ---------- getter/setter ----------

    @property
    def kanban(self) -> Optional[Kanban]:
        return self._kanban

    @property
    def pinned_tk_p(self) -> Optional[int]:
        """pinned `ThemeKanban` index"""
        return self._pinned_tk_p

    @property
    def pinned_ak_p(self) -> Optional[int]:
        """pinned `AlbumKanban` index"""
        return self._pinned_ak_p

    @kanban.setter
    def kanban(self, v: Optional[Kanban]) -> None:
        self.pinned_tk_p = None
        self._kanban = v
        self.kanban_changed.emit()

    @pinned_tk_p.setter
    def pinned_tk_p(self, v: Optional[int]) -> None:
        """pinned `ThemeKanban` index"""
        self.pinned_ak_p = None

        # save mdf immediately
        if self.timer_save_pinned_tk_mdf.isActive() and self.pinned_tk:
            self.timer_save_pinned_tk_mdf.stop()
            self.pinned_tk.save_metadata_file()

        if hasattr(self, "pinned_tk"):
            del self.pinned_tk

        self._pinned_tk_p = v
        self.pinned_tk_changed.emit()

    @pinned_ak_p.setter
    def pinned_ak_p(self, v: Optional[int]) -> None:
        """pinned `AlbumKanban` index"""
        if hasattr(self, "pinned_ak"):
            del self.pinned_ak

        self._pinned_ak_p = v
        self.pinned_ak_changed.emit()

    # ---------- derived property ----------

    @cached_property
    def pinned_tk(self) -> Optional[ThemeKanban]:
        """pinned `ThemeKanban`"""
        if self._kanban is None or self._pinned_tk_p is None:
            return None
        return self._kanban.theme_kanbans[self._pinned_tk_p]

    @cached_property
    def pinned_ak(self) -> Optional[AlbumKanban]:
        """pinned `AlbumKanban`"""
        if self._kanban is None or self._pinned_tk_p is None or self._pinned_ak_p is None:
            return None
        return self._kanban.theme_kanbans[self._pinned_tk_p].album_kanbans[self._pinned_ak_p]


app_context = _AppContext()






