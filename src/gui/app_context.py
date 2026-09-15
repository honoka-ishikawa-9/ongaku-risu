"""
GUI 运行时上下文
"""

from src.core.kanban import Kanban, ThemeKanban


class _AppContext:

    def __init__(self) -> None:
        self.kanban: Kanban | None = None
        # 当前选择的 ThemeKanban 索引
        self.current_tk_p: int | None = None

    @property
    def current_tk(self) -> ThemeKanban | None:
        """当前选择的 ThemeKanban"""
        if self.current_tk_p is None:
            return None
        return self.kanban.theme_kanbans[self.current_tk_p]

    def reload_kanban(self) -> None:
        """
        重新加载 Kanban。
        """
        if not self.kanban:
            return
        self.kanban = Kanban(self.kanban.metadata_dir, self.kanban.resource_dir)

    def reload_theme_kanban(self) -> None:
        """
        重新加载 ThemeKanban。
        """
        if not self.current_tk_p:
            return
        tk = self.kanban.theme_kanbans[self.current_tk_p]
        tk.__attrs_post_init__()
        tk.clear_cache()


app_context = _AppContext()






