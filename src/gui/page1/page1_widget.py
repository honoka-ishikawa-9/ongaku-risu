from PySide6.QtCore import Qt, QModelIndex
from PySide6.QtGui import QShortcut, QAction
from PySide6.QtWidgets import QWidget, QGridLayout, QLineEdit, QMenu, QApplication
from humanize import naturalsize
from typing import Optional

from src.core.basemodels import TrackMark
from src.core.i18n import g_i18n
from src.core.kanban import ResourceState
from src.gui.app_context import app_context
from src.gui.main_window_notify import show_dialog_msg, show_dialog_long_msg
from src.gui.page1.theme_table_view import ThemeTableView
from src.gui.settings_window import SettingsWindow
from src.gui.page_search.page_search_dialog import PageSearchDialog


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
        self.menu.addAction(g_i18n.UI_20261029_087586, self._action_search_mdf_repo)
        self.menu.addAction(g_i18n.UI_20260812_095800, self._action_show_stat_info)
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

        app_context.pinned_tk = app_context.kanban.theme_kanbans[ps[0]]
        app_context.pinned_tk_p = ps[0]
        # update vertical header
        self.theme_table_view.verticalHeader().viewport().update()

    def _action_show_settings_window(self) -> None:
        w = SettingsWindow(self)
        w.show()

    def _action_show_stat_info(self) -> None:
        if not app_context.kanban or not app_context.kanban.theme_kanbans:
            show_dialog_msg(g_i18n.UI_20251201_110774, title=g_i18n.UI_20260812_095800)
            return

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        params = []

        # paragraph 1
        _list = []
        total_c1 = total_c2 = total_c3 = 0
        for tk in app_context.kanban.theme_kanbans:
            c1 = sum(1 for ak in tk.album_kanbans if ak.resource_state != ResourceState.MISSING)
            c2 = sum(1 for ak in tk.album_kanbans for s in ak.track_file_stats if s)
            c3 = sum(s.st_size for ak in tk.album_kanbans for s in ak.track_file_stats if s)
            total_c1, total_c2, total_c3 = total_c1+c1, total_c2+c2, total_c3+c3
            _list.append((c1, c2, c3, tk.theme_name))
        _list.sort(reverse=True)

        params.extend((len(_list), total_c1, total_c2, naturalsize(total_c3, binary=True, format="%.2f")))
        string = ""
        for i in range(min(3, len(_list))):
            string += g_i18n.UI_20251201_110771.format(_list[i][-1], _list[i][0], _list[i][1], 
                                                       naturalsize(_list[i][2], binary=True, format="%.2f")) + "\n"
        params.append(string)

        # paragraph 2
        _list = []
        total_c1 = total_c2 = 0
        for tk in app_context.kanban.theme_kanbans:
            c1 = sum(1 for ak in tk.album_kanbans for t in ak.album.tracks if t.mark == TrackMark.FAVOURITE)
            c2 = sum(1 for ak in tk.album_kanbans for t in ak.album.tracks if t.mark != TrackMark.UNKNOWN)
            total_c1, total_c2 = total_c1+c1, total_c2+c2
            _list.append((c1, c2, tk.theme_name))
        _list.sort(reverse=True)

        params.extend((total_c2, total_c1))
        string = ""
        for i in range(min(3, len(_list))):
            string += g_i18n.UI_20251201_110772.format(_list[i][-1], _list[i][1], _list[i][0]) + "\n"
        params.append(string)

        # paragraph 3
        _list = []
        for tk in app_context.kanban.theme_kanbans:
            for ak in tk.album_kanbans:
                if not ak.album.tracks:
                    continue
                c1 = sum(1 for t in ak.album.tracks if t.mark == TrackMark.FAVOURITE)
                c2 = len(ak.album.tracks)
                if c2 >= 4:
                    _list.append((c1/c2, c1, c2, ak.album.album))
        _list.sort(reverse=True)

        string = ""
        for i in range(min(4, len(_list))):
            string += g_i18n.UI_20251201_110773.format(_list[i][3], _list[i][2], _list[i][1]) + "\n"
        params.append(string)

        QApplication.restoreOverrideCursor()
        show_dialog_long_msg(g_i18n.UI_20251201_110005.format(*params), title=g_i18n.UI_20260812_095800)

    def _action_search_mdf_repo(self) -> None:
        app_context.fetch_mdf_repo_info()
        dialogue = PageSearchDialog(self)
        dialogue.show()

        # when resize, table view re-render layout
        w = self.width() * 2 // 3
        h = self.height() // 2
        dialogue.resize(w, h)

        center_global = self.mapToGlobal(self.rect().center())
        dialogue.move(center_global.x() - w // 2, center_global.y() - h // 2)

        dialogue.exec()


