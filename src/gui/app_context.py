"""
GUI Application Runtime Context
"""

from src.core.kanban import Kanban, ThemeKanban


class _AppContext:

    def __init__(self) -> None:
        self.kanban: Kanban | None = None

        # current selected ThemeKanban index
        self.current_tk_p: int | None = None

    @property
    def current_tk(self) -> ThemeKanban | None:
        """current selected `ThemeKanban`"""
        if self.kanban is None or self.current_tk_p is None:
            return None
        return self.kanban.theme_kanbans[self.current_tk_p]


app_context = _AppContext()






