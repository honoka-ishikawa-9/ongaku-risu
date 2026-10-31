import os
from pathlib import Path
from typing import Literal, Optional

from PySide6.QtCore import Qt, QModelIndex, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QWidget, QGridLayout, QLineEdit, QMenu

from src.core.basemodels import TrackMark
from src.core.i18n import g_i18n
from src.core.kanban import ResourceState
from src.core.settings import g_settings
from src.external import convert_audio_bytes_to_wav
from src.external import open_in_explorer
from src.gui.app_context import app_context
from src.gui.helpers import with_busy_cursor
from src.gui.main_window_notify import show_toast_msg
from src.gui.page3.music_player_bar import MusicPlayerBar
from src.gui.page3.play_table_view import PlayTableView


class Page3Widget(QWidget):

    def setup_ui(self) -> None:
        grid_layout = QGridLayout()
        self.setLayout(grid_layout)
        grid_layout.setSpacing(5)
        grid_layout.setContentsMargins(0, 0, 0, 0)

        self.title_field = QLineEdit()
        self.title_field.setPlaceholderText(g_i18n.UI_20251231_180005)
        grid_layout.addWidget(self.title_field, 0, 1, 1, 1)

        self.artist_field = QLineEdit()
        self.artist_field.setPlaceholderText(g_i18n.UI_20251231_180006)
        grid_layout.addWidget(self.artist_field, 0, 2, 1, 1)

        self.album_field = QLineEdit()
        self.album_field.setPlaceholderText(g_i18n.UI_20251231_180007)
        grid_layout.addWidget(self.album_field, 0, 3, 1, 1)

        self.date_field = QLineEdit()
        self.date_field.setPlaceholderText(g_i18n.UI_20260403_083200)
        grid_layout.addWidget(self.date_field, 0, 4, 1, 1)

        self.mark_field = QLineEdit()
        self.mark_field.setPlaceholderText(g_i18n.UI_20251231_180008)
        grid_layout.addWidget(self.mark_field, 0, 5, 1, 1)

        self.play_table_view = PlayTableView()
        grid_layout.addWidget(self.play_table_view, 1, 0, 1, 6)

        self.music_player_bar = MusicPlayerBar()
        grid_layout.addWidget(self.music_player_bar, 2, 1, 1, 3)

        row_stretch = [0, 1, 0]
        [s and grid_layout.setRowStretch(i, s) for i, s in enumerate(row_stretch)]

        col_stretch = [1, 8, 4, 4, 1, 1]
        [s and grid_layout.setColumnStretch(i, s) for i, s in enumerate(col_stretch)]

    def setup_event(self) -> None:
        # pinned_tk_changed event
        _fields = (self.title_field, self.artist_field, self.album_field, self.date_field, self.mark_field)
        app_context.pinned_tk_changed.connect(lambda: [[x.blockSignals(True), x.clear(), x.blockSignals(False)] 
                                                       for x in _fields])
        app_context.pinned_tk_changed.connect(self.music_player_bar.set_media)
        # search field event
        self.title_field.textChanged.connect(lambda t: self.play_table_view.item_model.set_filter(1, t))
        self.artist_field.textChanged.connect(lambda t: self.play_table_view.item_model.set_filter(2, t))
        self.album_field.textChanged.connect(lambda t: self.play_table_view.item_model.set_filter(3, t))
        self.date_field.textChanged.connect(lambda t: self.play_table_view.item_model.set_filter(4, t))
        self.mark_field.textChanged.connect(lambda t: self.play_table_view.item_model.set_filter(5, t))
        # play_table_view event
        self.play_table_view.doubleClicked.connect(self._on_play_table_double_clicked)
        # music_player_bar event
        self.music_player_bar.playback_finished.connect(self._on_playback_finished)
        self.music_player_bar.prev_btn.clicked.connect(lambda: self._jump_to_row_without_mark(-1))
        self.music_player_bar.next_btn.clicked.connect(lambda: self._jump_to_row_without_mark(1))

    def setup_shortcut(self) -> None:
        QShortcut(Qt.Key.Key_Space, self, self.music_player_bar.toggle_play)
        QShortcut(Qt.Key.Key_Left, self, lambda: self.music_player_bar.skip(-3000))
        QShortcut(Qt.Key.Key_Right, self, lambda: self.music_player_bar.skip(3000))
        for k in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            QShortcut(k, self, self._on_shortcut_key_enter)
        QShortcut(QKeySequence("Alt+Up"), self, lambda: self._jump_to_row_without_mark(-1))
        QShortcut(QKeySequence("Alt+Down"), self, lambda: self._jump_to_row_without_mark(1))
        QShortcut(QKeySequence("-"), self, 
                  lambda: [self.play_table_view.mark_row([], TrackMark.LISTENED, replace=True), 
                           self.play_table_view.hightlight_row(self.play_table_view.next_row_of_selected())])
        QShortcut(QKeySequence("+"), self, 
                  lambda: [self.play_table_view.mark_row([], TrackMark.FAVOURITE, replace=True), 
                           self.play_table_view.hightlight_row(self.play_table_view.next_row_of_selected())])
        QShortcut(Qt.Key.Key_Escape, self, 
                  lambda: [x.clear() for x in [self.title_field, self.artist_field, self.album_field, self.date_field, self.mark_field]])
        QShortcut(Qt.Key.Key_Period, self, lambda: self.play_table_view.hightlight_row(self.play_table_view.item_model.get_row_of_playing_ij()))

    def setup_menu(self) -> None:
        self.menu = QMenu(self)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.setup_ui()
        self.setup_event()
        self.setup_shortcut()
        self.setup_menu()

    # ---------- event callbacks ----------

    def _jump_to_row_without_mark(self, direction: Literal[-1, 1]) -> None:
        if not app_context.pinned_tk:
            return

        layout_ps = self.play_table_view.item_model.layout_ps

        rows = range(len(layout_ps)) if direction == 1 else reversed(range(len(layout_ps)))

        for row in rows:
            p = layout_ps[row]
            i, j = self.play_table_view.item_model.kanban_ij[p]

            if (app_context.pinned_tk.album_kanbans[i].album.tracks[j].mark == TrackMark.UNKNOWN
                and app_context.pinned_tk.album_kanbans[i].track_resource_states[j] != ResourceState.MISSING):
                self.play_table_view.hightlight_row(row)
                break

        # jump to last row
        self.play_table_view.hightlight_row(row)

    def _on_play_table_double_clicked(self, index: QModelIndex) -> None:
        if not app_context.pinned_tk:
            return

        if index.column() != 0:
            return
        self._play(index.row())

    def _on_playback_finished(self) -> None:
        self.music_player_bar.set_media()
        playing_row = self.play_table_view.item_model.get_row_of_playing_ij()
        playing_row is not None and self.play_table_view.hightlight_row(playing_row + 1)

    def _on_shortcut_key_enter(self) -> None:
        if not app_context.pinned_tk:
            return

        ixs = self.play_table_view.selectedIndexes()
        if not ixs:
            return
        self._play(ixs[0].row())

    # ---------- helpers ----------

    @with_busy_cursor
    def _play(self, row: int) -> None:
        p = self.play_table_view.item_model.layout_ps[row]
        i, j = self.play_table_view.item_model.kanban_ij[p]
        self.play_table_view.hightlight_row(row)
        self.play_table_view.item_model.playing_ij = (i, j)
        self.play_table_view.verticalHeader().viewport().update()
        self.play_table_view.mark_row([row], TrackMark.LISTENED, replace=False)

        if not app_context.pinned_tk.album_kanbans[i].track_resource_states[j]:
            self._on_playback_finished()
            return

        data = app_context.pinned_tk.album_kanbans[i].read_path_bytes(app_context.pinned_tk.album_kanbans[i].track_paths[j])
        tmpfile = Path("./tmp/_kanban_playing.wav")
        convert_audio_bytes_to_wav(data, outfile=tmpfile)
        self.music_player_bar.set_media(tmpfile)


