import os

from PySide6.QtCore import Qt, QModelIndex, Signal
from PySide6.QtGui import QShortcut, QAction
from PySide6.QtWidgets import QWidget, QGridLayout, QLineEdit, QMenu

from src.core.i18n import g_i18n
from src.gui.app_context import app_context
from src.gui.main_window_notify import show_dialog_msg
from src.gui.page1.theme_table_view import ThemeTableView


class Page1Widget(QWidget):

    current_tk_changed = Signal()

    def setup_ui(self) -> None:
        """初始化 UI"""
        grid_layout = QGridLayout()
        self.setLayout(grid_layout)
        grid_layout.setSpacing(5)
        grid_layout.setContentsMargins(0, 0, 0, 0)

        self.name_field = QLineEdit()
        self.name_field.setPlaceholderText(g_i18n.UI_20251231_170000)
        grid_layout.addWidget(self.name_field, 0, 1, 1, 1)

        self.theme_table_view = ThemeTableView()
        grid_layout.addWidget(self.theme_table_view, 1, 0, 1, 3)

        col_stretch = [1, 8, 8]
        [s and grid_layout.setColumnStretch(i, s) for i, s in enumerate(col_stretch)]

    def setup_event(self) -> None:
        """初始化 事件"""
        self.name_field.textChanged.connect(lambda t: self.theme_table_view.item_model.set_filter(1, t))
        self.theme_table_view.doubleClicked.connect(self._on_theme_table_double_clicked)
        self.theme_table_view.action_edit_clicked.connect(self._action_edit)

    def setup_shortcut(self) -> None:
        """初始化 快捷键"""
        # Esc 键 重置搜索
        QShortcut(Qt.Key.Key_Escape, self, activated=lambda: [x.clear() for x in [self.name_field]])
        # Enter 键 播放当前主题看板
        for key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            QShortcut(key, self, activated=self._change_current_tk)
        # . 键 定位当前主题看板
        QShortcut(Qt.Key.Key_Period, self, activated=
                  lambda: self.theme_table_view.hightlight_row(self.theme_table_view.item_model.locate_playing_row()))

    def setup_menu(self) -> None:
        """初始化 浮窗菜单"""
        self.menu = QMenu(self)
        action = QAction(g_i18n.UI_20260812_095800, self)
        action.triggered.connect(
            lambda: show_dialog_msg(g_i18n.UI_20251201_110005.format(app_context.kanban.collecting_progress[0], 
                                                                        app_context.kanban.marking_progress[0])))
        self.menu.addAction(action)

    def __init__(self, parent: QWidget = None) -> None:
        super().__init__(parent)
        self.setup_ui()
        self.setup_event()
        self.setup_shortcut()
        self.setup_menu()

    def reset_view_model(self) -> None:
        self.theme_table_view.item_model.reset_model()
        self.theme_table_view.hightlight_row(0)

    # ---------- helpers ----------

    def _change_current_tk(self) -> None:
        ps = self.theme_table_view.get_selected_ps()
        if not ps:
            return

        app_context.current_tk_p = ps[0]
        # 更新视图 垂直表头
        self.theme_table_view.verticalHeader().viewport().update()
        self.current_tk_changed.emit()

    # ---------- event callbacks ----------

    def _on_theme_table_double_clicked(self, index: QModelIndex) -> None:
        # 双击 Path 列 选择主题
        if index.column() != 0:
            return
        self._change_current_tk()

    def _action_edit(self) -> None:
        """
        打开 主题元数据文件。
        """
        ps = self.theme_table_view.get_selected_ps()
        if not ps:
            return

        p = ps[0]
        os.startfile(app_context.kanban.theme_kanbans[p].theme_metadata_file)


