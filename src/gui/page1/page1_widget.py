import os
from typing import Optional

from PySide6.QtCore import Qt, QModelIndex
from PySide6.QtGui import QShortcut, QAction
from PySide6.QtWidgets import QWidget, QGridLayout, QLineEdit, QMenu

from src.core.i18n import g_i18n
from src.gui.app_context import app_context
from src.gui.main_window_notify import show_dialog_msg
from src.gui.page1.theme_table_view import ThemeTableView
from src.gui.settings_window import SettingsWindow


class Page1Widget(QWidget):

    def setup_ui(self) -> None:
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
        # kanban_changed event
        app_context.kanban_changed.connect(lambda: [self.name_field.blockSignals(True), 
                                                    self.name_field.clear(), 
                                                    self.name_field.blockSignals(False)])
        # search field event
        self.name_field.textChanged.connect(lambda t: self.theme_table_view.item_model.set_filter(1, t))

    def setup_shortcut(self) -> None:
        QShortcut(Qt.Key.Key_Escape, self, self.name_field.clear)
        for k in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            QShortcut(k, self, self._on_shortcut_key_enter)
        QShortcut(Qt.Key.Key_Period, self, 
                  lambda: self.theme_table_view.hightlight_row(self.theme_table_view.item_model.get_row_of_pinned_p()))

    def setup_menu(self) -> None:
        self.menu = QMenu(self)
        show_stat = lambda: app_context.kanban and show_dialog_msg(g_i18n.UI_20251201_110005.format(
            app_context.kanban.collecting_progress[0], app_context.kanban.marking_progress[0]))
        self.menu.addAction(g_i18n.UI_20260812_095800, show_stat)
        self.menu.addAction(g_i18n.UI_20261029_080000, self._action_show_settings_window)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setup_ui()
        self.setup_event()
        self.setup_shortcut()
        self.setup_menu()

    # ---------- event callbacks ----------

    def _on_shortcut_key_enter(self) -> None:
        ps = self.theme_table_view.get_selected_ps()
        if not ps:
            return

        app_context.pinned_tk_p = ps[0]
        # update vertical header
        self.theme_table_view.verticalHeader().viewport().update()

    def _action_show_settings_window(self) -> None:
        w = SettingsWindow(self)
        w.show()

