"""
GUI Application Runtime Context
"""
import sys
from pathlib import Path

from PySide6.QtCore import QObject, Signal, QTimer
from functools import cached_property
from typing import Optional

from src.core.kanban import Kanban, ThemeKanban, AlbumKanban
from src.gui.helpers import with_busy_cursor


executable = Path(sys.argv[0])

if executable.suffix == ".py":
    _ASSETS_DIRECTORY = "./assets"
else:
    _ASSETS_DIRECTORY = "./_internal/_assets"


class _AppContext(QObject):

    kanban_changed = Signal()
    pinned_tk_changed = Signal()
    pinned_ak_changed = Signal()

    def __init__(self) -> None:
        super().__init__()

        self._kanban: Optional[Kanban] = None
        self._pinned_tk: Optional[ThemeKanban] = None
        self._pinned_ak: Optional[AlbumKanban] = None

        self.timer_save_pinned_tk_mdf = QTimer(self)
        """timer for pinned `ThemeKanban` `save_metadata_file` method"""

        self.timer_save_pinned_tk_mdf.setSingleShot(True)
        self.timer_save_pinned_tk_mdf.setInterval(8 * 1000)
        self.timer_save_pinned_tk_mdf.timeout.connect(lambda: self._pinned_tk and with_busy_cursor(self._pinned_tk.save_metadata_file)())

    # ---------- getter/setter ----------

    @property
    def kanban(self) -> Optional[Kanban]:
        return self._kanban

    @property
    def pinned_tk(self) -> Optional[ThemeKanban]:
        """pinned `ThemeKanban`"""
        return self._pinned_tk

    @property
    def pinned_ak(self) -> Optional[AlbumKanban]:
        """pinned `AlbumKanban`"""
        return self._pinned_ak

    @kanban.setter
    def kanban(self, v: Optional[Kanban]) -> None:
        self.pinned_tk = None
        self._kanban = v
        self.kanban_changed.emit()

    @pinned_tk.setter
    def pinned_tk(self, v: Optional[ThemeKanban]) -> None:
        """pinned `ThemeKanban`"""
        self.pinned_ak = None

        # save mdf immediately
        if self.timer_save_pinned_tk_mdf.isActive() and self._pinned_tk:
            self.timer_save_pinned_tk_mdf.stop()
            self._pinned_tk.save_metadata_file()

        if hasattr(self, "pinned_tk_p"):
            del self.pinned_tk_p

        self._pinned_tk = v
        self.pinned_tk_changed.emit()

    @pinned_ak.setter
    def pinned_ak(self, v: Optional[AlbumKanban]) -> None:
        """pinned `AlbumKanban`"""
        if hasattr(self, "pinned_ak_p"):
            del self.pinned_ak_p

        self._pinned_ak = v
        self.pinned_ak_changed.emit()

    # ---------- derived property ----------

    @cached_property
    def pinned_tk_p(self) -> Optional[int]:
        """pinned `ThemeKanban` index"""
        if self._kanban is None or self._pinned_tk is None:
            return None
        return self._kanban.theme_kanbans.index(self._pinned_tk)

    @cached_property
    def pinned_ak_p(self) -> Optional[int]:
        """pinned `AlbumKanban` index"""
        if self._kanban is None or self._pinned_tk is None or self._pinned_ak is None:
            return None
        return self._pinned_tk.album_kanbans.index(self._pinned_ak)


app_context = _AppContext()






