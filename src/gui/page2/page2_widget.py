import json
import os
import shutil
import webbrowser
from pathlib import Path
from urllib.parse import quote

import pyperclip
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QShortcut, QAction
from PySide6.QtWidgets import QGridLayout, QLineEdit, QWidget, QMenu

from src.core.basemodel_similarity import tracks_assignment
from src.core.i18n import g_i18n
from src.core.kanban import AlbumKanban
from src.core.settings import g_settings
from src.core.storage import COVER_FILENAME, AUDIO_EXTS, track_stemnames, MAX_COVER_FILESIZE, album_stemname
from src.external import open_in_explorer, compress_png_file
from src.gui.app_context import app_context
from src.gui.helpers import with_busy_cursor
from src.gui.main_window_notify import show_toast_msg, show_question_long_msg, show_dialog_msg
from src.gui.page2.album_table_view import AlbumTableView
from src.gui.page2.cover_label import CoverLabel
from src.gui.page2.link_combo_box import LinkComboBox
from src.gui.page2.track_table_view import TrackTableView
from src.operations._common import analyze_track
from src.utils import convert_to_png, PILLOW_IMG_EXTS


class Page2Widget(QWidget):

    def setup_ui(self) -> None:
        """初始化 UI"""
        grid_layout = QGridLayout()
        self.setLayout(grid_layout)
        grid_layout.setSpacing(1)
        grid_layout.setContentsMargins(0, 0, 0, 0)

        self.album_field = QLineEdit()
        self.album_field.setPlaceholderText(g_i18n.UI_20251231_180000)
        grid_layout.addWidget(self.album_field, 0, 0, 1, 1)

        self.catno_field = QLineEdit()
        self.catno_field.setPlaceholderText(g_i18n.UI_20251231_180001)
        grid_layout.addWidget(self.catno_field, 0, 1, 1, 1)

        self.date_field = QLineEdit()
        self.date_field.setPlaceholderText(g_i18n.UI_20251231_180003)
        grid_layout.addWidget(self.date_field, 0, 2, 1, 1)

        self.track_field = QLineEdit()
        self.track_field.setPlaceholderText(g_i18n.UI_20251231_180004)
        grid_layout.addWidget(self.track_field, 0, 3, 1, 1)

        self.link_box = LinkComboBox()
        grid_layout.addWidget(self.link_box, 0, 4, 1, 1)

        self.album_table_view = AlbumTableView()
        grid_layout.addWidget(self.album_table_view, 1, 0, 1, 3)

        self.track_table_view = TrackTableView()
        grid_layout.addWidget(self.track_table_view, 1, 3, 1, 3)

        col_stretch = [5, 1, 1, 2, 2, 1]
        [s and grid_layout.setColumnStretch(i, s) for i, s in enumerate(col_stretch)]

        self.cover_label = CoverLabel(self)

    def setup_event(self) -> None:
        """初始化 事件"""
        # 搜索框
        self.album_field.textChanged.connect(lambda t: self.album_table_view.item_model.set_filter(1, t))
        self.catno_field.textChanged.connect(lambda t: self.album_table_view.item_model.set_filter(2, t))
        self.date_field.textChanged.connect(lambda t: self.album_table_view.item_model.set_filter(3, t))
        self.track_field.textChanged.connect(lambda t: self.album_table_view.item_model.set_filter(100, t))
        # album_table_view 布局变化时
        self.album_table_view.item_model.layoutChanged.connect(self.track_table_view.item_model.reset_album_kanban)
        self.album_table_view.item_model.layoutChanged.connect(lambda: self.album_table_view.hightlight_row(0))
        self.album_table_view.selectionModel().selectionChanged.connect(self._on_album_view_selected)
        # view 拖入路径
        self.album_table_view.paths_dropped.connect(self._on_paths_dropped)
        self.track_table_view.paths_dropped.connect(self._on_paths_dropped)
        # view 右键菜单动作
        self.track_table_view.action_copy_filename_clicked.connect(self._action_copy_track_filename)
        self.album_table_view.action_delete_clicked.connect(self._action_delete)
        self.album_table_view.action_locate_clicked.connect(self._action_locate)
        self.album_table_view.action_search_cover_clicked.connect(self._action_search_cover)
        # view 编辑数据
        self.track_table_view.item_model.dataChanged.connect(self._save_mdf_timer.start)
        self.album_table_view.item_model.dataChanged.connect(self._save_mdf_timer.start)
        # cover_label 输入封面
        self.cover_label.image_pasted.connect(self._on_image_pasted)
        # link_box 输入链接
        self.link_box.link_added.connect(self._save_mdf_timer.start)

    def setup_shortcut(self) -> None:
        """初始化 快捷键"""
        # Esc 键 重置搜索
        QShortcut(Qt.Key.Key_Escape, self, activated=
            lambda: [x.clear() for x in [self.album_field, self.catno_field, self.date_field, self.track_field]])
        # ~ 键 调节封面透明度
        QShortcut(Qt.Key.Key_QuoteLeft, self, activated=self.cover_label.change_opacity)

    def setup_menu(self) -> None:
        """初始化 浮窗菜单"""
        self.menu = QMenu(self)
        action = QAction(g_i18n.UI_20260403_082000, self)
        action.triggered.connect(self._action_edit)
        self.menu.addAction(action)
        action = QAction(g_i18n.UI_20260403_082002, self)
        action.triggered.connect(self._action_copy_metadata_filepath)
        self.menu.addAction(action)

    def __init__(self, parent: QWidget = None) -> None:
        super().__init__(parent)

        # 保存元数据文件 防抖定时器 10 秒
        self._save_mdf_timer = QTimer(self)
        self._save_mdf_timer.setSingleShot(True)
        self._save_mdf_timer.setInterval(10000)
        self._save_mdf_timer.timeout.connect(lambda: [show_toast_msg(g_i18n.UI_20251231_180010), 
                                                  with_busy_cursor(app_context.current_tk.save_metadata_file)()])

        self.setup_ui()
        self.setup_event()
        self.setup_shortcut()
        self.setup_menu()

    def reset_view_model(self) -> None:
        # 清空搜索框
        [x.clear() for x in [self.album_field, self.catno_field, self.date_field, self.track_field]]
        self.cover_label.set_album_kanban(None)
        self.album_table_view.item_model.reset_model()
        self.track_table_view.item_model.reset_album_kanban(None)
        self.album_table_view.hightlight_row(0)

    # ---------- event callbacks ----------

    @with_busy_cursor
    def _on_image_pasted(self, data: bytes) -> None:
        if not self.cover_label.album_kanban:
            return

        os.makedirs(self.cover_label.album_kanban.album_dir, exist_ok=True)
        Path(self.cover_label.album_kanban.album_dir, COVER_FILENAME).write_bytes(convert_to_png(data))
        self.cover_label.album_kanban.clear_cache()
        self.album_table_view.viewport().update()
        self.cover_label.set_album_kanban(self.cover_label.album_kanban)

    def _on_album_view_selected(self, *args, **kwargs) -> None:
        ps = self.album_table_view.get_selected_ps()
        if not ps:
            return

        # 多选行时不更新
        if len(ps) > 1:
            return

        # 更新组件
        album_kanban = app_context.current_tk.album_kanbans[ps[0]]
        self.track_table_view.item_model.reset_album_kanban(album_kanban)
        self.cover_label.set_album_kanban(album_kanban)
        self.link_box.set_album_kanban(album_kanban)

    def _action_copy_track_filename(self) -> None:
        """
        复制 track 文件名。
        """
        if not self.track_table_view.item_model.album_kanban:
            return
        ps = self.track_table_view.get_selected_ps()
        filenames = track_stemnames(self.track_table_view.item_model.album_kanban.album)
        text = "\n".join(filenames[p] for p in ps)
        pyperclip.copy(text)

    def _action_edit(self) -> None:
        """
        打开 主题 元数据文件。
        """
        if not app_context.current_tk:
            return
        os.startfile(app_context.current_tk.theme_metadata_file)

    def _action_copy_metadata_filepath(self) -> None:
        """
        复制 主题 元数据文件路径。
        """
        if not app_context.current_tk:
            return
        pyperclip.copy(app_context.current_tk.theme_metadata_file)

    def _action_delete(self) -> None:
        """
        删除所选 album 。
        """
        if not app_context.current_tk:
            return
        ps = self.album_table_view.get_selected_ps()
        if not ps:
            return
        if not show_question_long_msg(g_i18n.UI_20260404_090301.format(len(ps))):
            return
        app_context.current_tk.album_kanbans = [ak for i, ak in enumerate(app_context.current_tk.album_kanbans) 
                                           if i not in ps]
        app_context.current_tk.save_metadata_file()
        self.reset_view_model()

    def _action_locate(self) -> None:
        """
        打开所选 album 的资源位置。
        """
        if not app_context.current_tk:
            return
        ps = self.album_table_view.get_selected_ps()
        if not ps:
            return
        p = ps[0]
        if os.path.isfile(app_context.current_tk.album_kanbans[p].album_archive):
            open_in_explorer(app_context.current_tk.album_kanbans[p].album_archive)
        else:
            open_in_explorer(app_context.current_tk.album_kanbans[p].album_dir)

    def _action_search_cover(self) -> None:
        """
        搜索所选 album 的封面。
        """
        if not app_context.current_tk:
            return
        
        sources = g_settings.cov_sources
        country = g_settings.cov_country

        ps = self.album_table_view.get_selected_ps()
        for p in ps:
            album = quote(app_context.current_tk.album_kanbans[p].album.album)
            url = f"https://www.google.com/search?q={album}&udm=2"
            webbrowser.open(url)
            url = f"https://covers.musichoarders.xyz/?sources={sources}&country={country}&album={album}"
            webbrowser.open(url)

    def _on_paths_dropped(self, paths: list[str]) -> None:
        """
        响应路径拖入。
        """
        ps = self.album_table_view.get_selected_ps()
        # album view 至少 选中一个
        if not ps:
            show_dialog_msg(g_i18n.UI_20260404_143700)
            return

        paths: list[Path] = list(map(Path, paths))
        aks: list[AlbumKanban] = [app_context.current_tk.album_kanbans[p] for p in ps]

        # 是否添加了新的 track 信息
        _add_track = False

        # 选中多个 album item ，拖入多个文件夹，路径数量必须等于 album item 选中数
        if all(p.is_dir() for p in paths) and len(paths) == len(ps):
            # 按顺序匹配 album item 和文件夹
            for p, ak in zip(paths, aks):
                src_files = [f for f in p.rglob("*") if f.suffix.lower() in AUDIO_EXTS]
                # album tracks 信息为空时
                if not len(ak.album.tracks):
                    self._add_new_tracks(src_files, ak)
                    self._save_mdf_timer.start()
                    _add_track = True
                # 音频文件数量等于 tracks 数量时
                elif len(src_files) == len(ak.album.tracks):
                    self._shelve_track_files(src_files, ak)                
            # 刷新看板 更新视图
            [ak.clear_cache() for ak in aks]
            self.album_table_view.viewport().update()
            _add_track and self.track_table_view.item_model.reset_album_kanban(aks[0])
            return

        exts = set(p.suffix.lower() for p in paths)
        # 选中多个 album item ，拖入多个图片
        if exts.issubset(PILLOW_IMG_EXTS):
            # 路径数量为一个时
            if len(paths) == 1:
                [self._shelve_cover_file(paths[0], ak) for ak in aks]
            # 路径数量等于 album view 选中数时
            elif len(paths) == len(ps):
                [self._shelve_cover_file(*args) for args in zip(paths, aks)]
            # 无效时
            else:
                show_dialog_msg(g_i18n.UI_20260404_143700)
                return
            # 刷新看板 更新视图
            [ak.clear_cache() for ak in aks]
            self.album_table_view.viewport().update()
            self.cover_label.set_album_kanban(aks[0])
            return

        # 选中一个 album item ，选中多个 track item ，拖入多个音频文件
        track_ps = self.track_table_view.get_selected_ps()
        if exts.issubset(AUDIO_EXTS) and len(ps) == 1:
            # album tracks 信息为空时
            if not len(aks[0].album.tracks):
                self._add_new_tracks(paths, aks[0])
                self._save_mdf_timer.start()
                _add_track = True
            # 路径数量为一个 且 选中一个 track item 时
            elif len(paths) == 1 and len(track_ps) == 1:
                self._shelve_track_file(paths[0], aks[0], track_ps[0])
            # 路径数量为一个 且 album 只有一个 track 时
            elif len(paths) == 1 and len(aks[0].album.tracks) == 1:
                self._shelve_track_file(paths[0], aks[0], 0)
            # 路径数量为多个时
            else:
                self._shelve_track_files(paths, aks[0], track_ps)
            # 刷新看板 更新视图
            [ak.clear_cache() for ak in aks]
            self.album_table_view.viewport().update()
            if _add_track:
                self.track_table_view.item_model.reset_album_kanban(aks[0])
            else:
                self.track_table_view.viewport().update()
            return

        # 无效时
        show_dialog_msg(g_i18n.UI_20260404_143700)

    # ---------- helpers ----------

    @with_busy_cursor
    def _shelve_cover_file(self, src: Path, ak: AlbumKanban) -> None:
        os.makedirs(ak.album_dir, exist_ok=True)
        dst = Path(ak.album_dir, COVER_FILENAME)
        dst.write_bytes(convert_to_png(src.read_bytes()))
        if dst.stat().st_size >= MAX_COVER_FILESIZE:
            compress_png_file(dst)

    @with_busy_cursor
    def _shelve_track_file(self, src: Path, ak: AlbumKanban, track_p: int) -> None:
        os.makedirs(ak.album_dir, exist_ok=True)
        dst = Path(ak.album_dir, track_stemnames(ak.album)[track_p] + src.suffix.lower())
        shutil.move(src, dst)

    @with_busy_cursor
    def _shelve_track_files(self, src_files: list[Path], ak: AlbumKanban, track_ps: list[int] = None) -> None:
        os.makedirs(ak.album_dir, exist_ok=True)

        if not track_ps:
            track_ps = list(range(0, len(ak.album.tracks)))

        src_tracks = list(map(analyze_track, src_files))
        dst_tracks = [ak.album.tracks[p] for p in track_ps]
        row_ind, col_ind, aver_similarity, _ = tracks_assignment(src_tracks, dst_tracks)

        dst_names = track_stemnames(ak.album)
        dst_names = [dst_names[p] for p in track_ps]

        _map: dict[Path, Path] = {src_files[r]: Path(ak.album_dir, dst_names[c] + src_files[r].suffix.lower())
                                    for r, c in zip(row_ind, col_ind)}
        _map = dict(sorted(_map.items(), key=lambda item: item[1].name))

        text = g_i18n.UI_20260403_210000.format(src_files[0].parent.name, ak.album.album, str(round(aver_similarity, 2)))
        text += "\n"*2 + "\n".join(f"    {k.name}\n->  {v.name}\n" for k, v in _map.items())
        if not show_question_long_msg(text):
            return

        [shutil.move(src, dst) for src, dst in _map.items()]

    @with_busy_cursor
    def _add_new_tracks(self, src_files: list[Path], ak: AlbumKanban) -> None:
        src_files = list(sorted(src_files))
        tracks = tuple(map(analyze_track, src_files))

        # 自动分配 tracknumber
        if not any(t.tracknumber for t in tracks):
            for i, t in enumerate(tracks):
                t.tracknumber = i + 1
        
        track2file = dict(zip(tracks, src_files))

        text = g_i18n.UI_20260404_090300 + "\n" \
            + "\n".join(json.dumps((t.tracknumber, t.title, t.artist), ensure_ascii=False) for t in tracks)
        if not show_question_long_msg(text):
            return

        # 更新 专辑看板
        ak.album.tracks = tracks
        ak.album_dir = str(Path(ak.album_dir).with_name(album_stemname(ak.album)))
        ak.album_archive = str(Path(ak.album_archive).with_stem(album_stemname(ak.album)))

        os.makedirs(ak.album_dir, exist_ok=True)

        for i, name in enumerate(track_stemnames(ak.album)):
            src = track2file[ak.album.tracks[i]]
            dst = Path(ak.album_dir, name + src.suffix.lower())
            shutil.move(src, dst)



