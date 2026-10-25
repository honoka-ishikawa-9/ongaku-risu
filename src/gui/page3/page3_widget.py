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
        """初始化 UI"""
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
        """初始化 事件"""
        # 搜索框
        self.title_field.textChanged.connect(lambda t: self.play_table_view.item_model.set_filter(1, t))
        self.artist_field.textChanged.connect(lambda t: self.play_table_view.item_model.set_filter(2, t))
        self.album_field.textChanged.connect(lambda t: self.play_table_view.item_model.set_filter(3, t))
        self.date_field.textChanged.connect(lambda t: self.play_table_view.item_model.set_filter(4, t))
        self.mark_field.textChanged.connect(lambda t: self.play_table_view.item_model.set_filter(5, t))
        # play_table_view 双击
        self.play_table_view.doubleClicked.connect(self._on_track_table_double_clicked)
        # play_table_view 右键菜单动作
        self.play_table_view.favourite_selected.connect(lambda: self._set_track_mark([], TrackMark.FAVOURITE, replace=True))
        self.play_table_view.unfavourite_selected.connect(lambda: self._set_track_mark([], TrackMark.LISTENED, replace=True))
        self.play_table_view.clear_selected.connect(lambda: self._set_track_mark([], TrackMark.UNKNOWN, replace=True))
        self.play_table_view.open_file_selected.connect(self._action_open_file)
        # play_table_view 编辑
        self.play_table_view.item_model.dataChanged.connect(self._save_mdf_timer.start)
        # 播放器事件
        self.music_player_bar.playback_finished.connect(self._on_playback_finished)
        self.music_player_bar.prev_btn.clicked.connect(lambda: self._search_no_mark_ix(-1))
        self.music_player_bar.next_btn.clicked.connect(lambda: self._search_no_mark_ix(1))

    def setup_shortcut(self) -> None:
        """初始化 快捷键"""
        # 空格键 播放/暂停
        QShortcut(Qt.Key.Key_Space, self, activated=self.music_player_bar.toggle_play)
        # 方向键 播放进度左右快进
        QShortcut(Qt.Key.Key_Left, self, activated=lambda: self.music_player_bar.skip(-3000))
        QShortcut(Qt.Key.Key_Right, self, activated=lambda: self.music_player_bar.skip(3000))
        # Enter 键 播放当前行
        for key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            QShortcut(key, self, activated=self._play_selected)
        # Alt+Up 键 播放上一首未听过歌曲
        QShortcut(QKeySequence("Alt+Up"), self, activated=lambda: self._search_no_mark_ix(-1))
        # Alt+Down 键 播放下一首未听过歌曲
        QShortcut(QKeySequence("Alt+Down"), self, activated=lambda: self._search_no_mark_ix(1))
        # - 键 标记听过
        QShortcut(QKeySequence("-"), self, activated=
                  lambda: [self._set_track_mark([], TrackMark.LISTENED, replace=True), 
                           self.play_table_view.hightlight_row(self._index_below_selected().row())])
        # + 键 标记喜欢
        QShortcut(QKeySequence("+"), self, activated=
                  lambda: [self._set_track_mark([], TrackMark.FAVOURITE, replace=True), 
                           self.play_table_view.hightlight_row(self._index_below_selected().row())])
        # Esc 键 重置搜索
        QShortcut(Qt.Key.Key_Escape, self, activated=
                  lambda: [x.clear() for x in [self.title_field, self.artist_field, self.album_field, self.date_field, self.mark_field]])
        # . 键 定位当前播放行
        QShortcut(Qt.Key.Key_Period, self, activated=lambda: self.play_table_view.hightlight_row(self.play_table_view.item_model.get_row_of_playing_ij()))

    def setup_menu(self) -> None:
        """初始化 浮窗菜单"""
        self.menu = QMenu(self)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self._save_mdf_timer = QTimer(self)
        self._save_mdf_timer.setSingleShot(True)
        self._save_mdf_timer.setInterval(5000)
        self._save_mdf_timer.timeout.connect(lambda: [show_toast_msg(g_i18n.UI_20260403_083201), 
                                                  with_busy_cursor(app_context.pinned_tk.save_metadata_file)()])

        self.setup_ui()
        self.setup_event()
        self.setup_shortcut()
        self.setup_menu()

    def reset_view_model(self) -> None:
        # 清空搜索框
        [x.clear() for x in [self.title_field, self.artist_field, self.album_field, self.date_field, self.mark_field]]
        self.play_table_view.item_model.reset_model()
        self.play_table_view.hightlight_row(0)
        # 清空播放
        self.music_player_bar.set_media()

    # ---------- helpers ----------

    def _set_track_mark(self, rows: list[int] = [], mark: TrackMark = TrackMark.UNKNOWN, replace: bool = False) -> None:
        if rows:
            model_indexs = [self.play_table_view.item_model.createIndex(r, 5) for r in rows]
        else:
            model_indexs = list(ix for ix in self.play_table_view.selectedIndexes() if ix.column() == 5)
        for ix in model_indexs:
            if int(self.play_table_view.item_model.data(ix, Qt.ItemDataRole.EditRole)) != TrackMark.UNKNOWN and not replace:
                continue
            self.play_table_view.item_model.setData(ix, mark, Qt.ItemDataRole.EditRole)

    def _index_below_selected(self) -> QModelIndex:
        ixs = self.play_table_view.selectedIndexes()
        if not ixs:
            return
        ix = ixs[-1]
        next_ix = ix.siblingAtRow(ix.row() + 1)

        return next_ix if next_ix.isValid() else ix

    @with_busy_cursor
    def _play(self, row: int) -> None:
        p = self.play_table_view.item_model.layout_ps[row]
        i, j = self.play_table_view.item_model.kanban_ij[p]
        # 更新播放图标
        self.play_table_view.hightlight_row(row)
        self.play_table_view.item_model.playing_ij = (i, j)
        self.play_table_view.verticalHeader().viewport().update()
        # 更新 track mark
        self._set_track_mark([row], TrackMark.LISTENED, replace=False)
        # 文件不存在时
        if not app_context.pinned_tk.album_kanbans[i].track_resource_states[j]:
            self._on_playback_finished()
            return
        # 播放
        data = app_context.pinned_tk.album_kanbans[i].read_path_bytes(app_context.pinned_tk.album_kanbans[i].track_paths[j])
        tmpfile = Path(g_settings.TMP_DIRECTORY, ".kanban_playing.wav")
        convert_audio_bytes_to_wav(data, outfile=tmpfile)
        self.music_player_bar.set_media(tmpfile)

    # ---------- event callbacks ----------

    def _search_no_mark_ix(self, direction: Literal[-1, 1]) -> None:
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

        self.play_table_view.hightlight_row(row)

    def _on_track_table_double_clicked(self, index: QModelIndex) -> None:
        # 双击 Size 列 播放
        if index.column() != 0:
            return
        self._play(index.row())

    def _on_playback_finished(self) -> None:
        # 清空播放器
        self.music_player_bar.set_media()
        # 高光下一行
        playing_row = self.play_table_view.item_model.get_row_of_playing_ij()
        playing_row is not None and self.play_table_view.hightlight_row(playing_row + 1)

    def _play_selected(self) -> None:
        ixs = self.play_table_view.selectedIndexes()
        if not ixs:
            return
        # 播放选择的第一个
        self._play(ixs[0].row())

    def _action_open_file(self) -> None:
        """
        资源管理器打开 track 。
        """
        ixs = self.play_table_view.selectedIndexes()
        if not ixs:
            return
        # 选择的第一个
        row = ixs[0].row()
        p = self.play_table_view.item_model.layout_ps[row]
        i, j = self.play_table_view.item_model.kanban_ij[p]

        if app_context.pinned_tk.album_kanbans[i].track_resource_states[j] == ResourceState.MISSING:
            return

        if os.path.isfile(app_context.pinned_tk.album_kanbans[i].album_archive):
            open_in_explorer(app_context.pinned_tk.album_kanbans[i].album_archive)
        else:
            open_in_explorer(os.path.join(*app_context.pinned_tk.album_kanbans[i].track_paths[j]))


