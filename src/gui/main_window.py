from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QShortcut, QIcon
from PySide6.QtWidgets import QWidget, QPushButton, QVBoxLayout, QStackedWidget

from src.core.i18n import g_i18n
from src.core.settings import g_settings
from src.gui.app_context import app_context
from src.gui.color_theme import BUTTON_QSS
from src.gui.helpers import with_busy_cursor
from src.gui.page1.page1_widget import Page1Widget
from src.gui.page2.page2_widget import Page2Widget
from src.gui.page3.page3_widget import Page3Widget


class MainWindow(QWidget):

    def setup_ui(self) -> None:
        """初始化 UI"""
        self.setWindowTitle("Kanban")
        # 字体高度
        fh = self.fontMetrics().height()

        layout = QVBoxLayout()
        self.setLayout(layout)
        layout.setSpacing(1)
        layout.setContentsMargins(0, 0, 0, 0)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        self.page1 = Page1Widget()
        self.stack.addWidget(self.page1)
        self.page2 = Page2Widget()
        self.stack.addWidget(self.page2)
        self.page3 = Page3Widget()
        self.stack.addWidget(self.page3)

        self.page_prev_btn = QPushButton(QIcon(f"./assets/{g_settings.ui_color_theme}/page_prev.png"), "", parent=self)
        self.page_prev_btn.setToolTip(g_i18n.UI_20260101_112220)
        self.page_prev_btn.setFixedSize(fh*1.5, fh*1.5)
        self.page_prev_btn.setIconSize(self.page_prev_btn.size())

        self.menu_btn = QPushButton(QIcon(f"./assets/{g_settings.ui_color_theme}/details.png"), "", parent=self)
        self.menu_btn.setToolTip(g_i18n.UI_20260403_210001)
        self.menu_btn.setFixedSize(fh*1.5, fh*1.5)
        self.menu_btn.setIconSize(self.menu_btn.size())

        self.page_next_btn = QPushButton(QIcon(f"./assets/{g_settings.ui_color_theme}/page_next.png"), "", parent=self)
        self.page_next_btn.setToolTip(g_i18n.UI_20260101_112221)
        self.page_next_btn.setFixedSize(fh*1.5, fh*1.5)
        self.page_next_btn.setIconSize(self.page_next_btn.size())

        btn_qss = BUTTON_QSS.format(int(fh*0.75))
        [b.setStyleSheet(btn_qss) for b in [self.page_prev_btn, self.menu_btn, self.page_next_btn]]

    def setup_event(self) -> None:
        """初始化 事件"""
        self.menu_btn.clicked.connect(self._on_menu_btn_clicked)
        self.page_prev_btn.clicked.connect(lambda: self._change_page((self.stack.currentIndex()-1)%3))
        self.page_next_btn.clicked.connect(lambda: self._change_page((self.stack.currentIndex()+1)%3))
        self.page1.current_tk_changed.connect(self._on_current_tk_changed)

    def setup_shortcut(self) -> None:
        """初始化 快捷键"""
        # Tab 键 切换页面
        shortcut = QShortcut(Qt.Key.Key_Tab, self, activated=lambda: self._change_page((self.stack.currentIndex()+1)%3))
        shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        # F5 键 重新加载看板
        QShortcut(Qt.Key.Key_F5, self, activated=self._reload_kanban)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setup_ui()
        self.setup_event()
        self.setup_shortcut()
        self.page1.reset_view_model()
        self.page2.reset_view_model()
        self.page3.reset_view_model()

    # ----------override ----------

    def resizeEvent(self, event) -> None:
        self._set_btns_geometry()
        super().resizeEvent(event)

    # ---------- helpers ----------

    def _set_btns_geometry(self) -> None:
        index = self.stack.currentIndex()
        if index == 2:
            self.page_prev_btn.move(0, 0)
            self.menu_btn.move(self.page_prev_btn.geometry().right(), 0)
            self.page_next_btn.move(self.menu_btn.geometry().right(), 0)
        else:
            self.page_next_btn.move(self.width() - self.page_prev_btn.width(), 0)
            self.menu_btn.move(self.width() - self.page_prev_btn.width()*2, 0)
            self.page_prev_btn.move(self.width() - self.page_prev_btn.width()*3, 0)

    # ---------- event callbacks ----------

    @with_busy_cursor
    def _reload_kanban(self) -> None:
        index = self.stack.currentIndex()
        if index == 0:
            app_context.reload_kanban()
            self.page1.reset_view_model()
            self.page2.reset_view_model()
            self.page3.reset_view_model()
        elif index in (1, 2):
            app_context.reload_theme_kanban()
            self.page2.reset_view_model()
            self.page3.reset_view_model()

    @with_busy_cursor
    def _change_page(self, index: int) -> None:
        # 切换至 page1 时 刷新当前主题看板缓存
        if index == 0 and app_context.pinned_tk_p is not None:
            app_context.pinned_tk.clear_cache()
        self.stack.setCurrentIndex(index)
        self._set_btns_geometry()
        # 切换页面 聚焦 view
        views = [self.page1.theme_table_view, self.page2.album_table_view, self.page3.play_table_view]
        views[index].setFocus()

    @with_busy_cursor
    def _on_current_tk_changed(self) -> None:
        self.page2.reset_view_model()
        self.page3.reset_view_model()
        self.setWindowTitle(f"KanBan - {app_context.pinned_tk.theme_name}")

    def _on_menu_btn_clicked(self) -> None:
        page = [self.page1, self.page2, self.page3][self.stack.currentIndex()]
        pos = self.menu_btn.mapToGlobal(self.menu_btn.rect().bottomLeft())
        page.menu.exec(pos)


