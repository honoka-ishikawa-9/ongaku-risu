"""
GUI Application Runtime Context
"""

from typing import Optional

from PySide6.QtCore import QObject, Signal

from src.core.kanban import Kanban, ThemeKanban, AlbumKanban


class _AppContext(QObject):

    kanban_changed = Signal()
    current_tk_changed = Signal()
    current_ak_changed = Signal()

    def __init__(self) -> None:
        super().__init__()

        self._kanban: Optional[Kanban] = None

        # current selected ThemeKanban index
        self._current_tk_p: Optional[int] = None

        # current selected AlbumKanban index
        self._current_ak_p: Optional[int] = None

    # ---------- getter/setter ----------

    @property
    def kanban(self) -> Optional[Kanban]:
        return self._kanban

    @property
    def current_tk_p(self) -> Optional[int]:
        return self._current_tk_p

    @property
    def current_ak_p(self) -> Optional[int]:
        return self._current_ak_p

    @kanban.setter
    def kanban(self, v: Optional[Kanban]) -> None:
        self.current_tk_p = None
        self._kanban = v
        self.kanban_changed.emit()

    @current_tk_p.setter
    def current_tk_p(self, v: Optional[int]) -> None:
        self.current_ak_p = None
        self._current_tk_p = v
        self.current_tk_changed.emit()

    @current_ak_p.setter
    def current_ak_p(self, v: Optional[int]) -> None:
        self._current_ak_p = v
        self.current_ak_changed.emit()

    # ---------- derived property ----------

    @property
    def current_tk(self) -> Optional[ThemeKanban]:
        """current selected `ThemeKanban`"""
        if self._kanban is None or self._current_tk_p is None:
            return None
        return self._kanban.theme_kanbans[self._current_tk_p]

    @property
    def current_ak(self) -> Optional[AlbumKanban]:
        """current selected `AlbumKanban`"""
        if self._kanban is None or self._current_tk_p is None or self._current_ak_p is None:
            return None
        return self._kanban.theme_kanbans[self._current_tk_p].album_kanbans[self._current_ak_p]


app_context = _AppContext()






