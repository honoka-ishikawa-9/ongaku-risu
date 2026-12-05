import os
import os
import pyperclip
import shutil
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QShortcut, QAction, QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QGridLayout, QLineEdit, QWidget, QMenu, QDialog, QApplication
from pathlib import Path
from typing import Optional

from src.core.basemodel_similarity import tracks_assignment
from src.core.i18n import g_i18n
from src.core.kanban import AlbumKanban
from src.core.storage import COVER_FILENAME, AUDIO_EXTS, track_stemnames, MAX_COVER_FILESIZE, album_stemname
from src.external import compress_png_file
from src.gui.app_context import app_context
from src.gui.components.list_check_dialog import ListCheckDialog
from src.gui.helpers import with_busy_cursor
from src.gui.main_window_notify import show_dialog_msg
from src.gui.page2.album_table_view import AlbumTableView
from src.gui.page2.cover_label import CoverLabel
from src.gui.page2.link_combo_box import LinkComboBox
from src.gui.page2.track_table_view import TrackTableView
from src.workbench._common import guess_track
from src.utils import convert_to_png, PILLOW_IMG_EXTS


class Page2Widget(QWidget):

    def setup_ui(self) -> None:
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
        # pinned_tk_changed event
        _fields= (self.album_field, self.catno_field, self.date_field, self.track_field)
        app_context.pinned_tk_changed.connect(lambda: [[x.blockSignals(True), x.clear(), x.blockSignals(False)] 
                                                       for x in _fields])
        # search field event
        self.album_field.textChanged.connect(lambda t: self.album_table_view.item_model.set_filter(1, t))
        self.catno_field.textChanged.connect(lambda t: self.album_table_view.item_model.set_filter(2, t))
        self.date_field.textChanged.connect(lambda t: self.album_table_view.item_model.set_filter(3, t))
        self.track_field.textChanged.connect(lambda t: self.album_table_view.item_model.set_filter(100, t))
        # cover_label event
        self.cover_label.image_pasted.connect(self._on_cover_image_pasted)

    def setup_shortcut(self) -> None:
        QShortcut(Qt.Key.Key_Escape, self, lambda: [x.clear() for x in [self.album_field, self.catno_field, self.date_field, self.track_field]])
        QShortcut(Qt.Key.Key_QuoteLeft, self, self.cover_label.toggle_opacity)

    def setup_menu(self) -> None:
        self.menu = QMenu(self)
        self.menu.addAction(g_i18n.UI_20260403_082000, self._action_open_mdf)
        self.menu.addAction(g_i18n.UI_20260403_082002, self._action_copy_mdf_name)
        self.menu.addAction(g_i18n.UI_20260403_082003, self._action_copy_mdf_path)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)

        self.setAcceptDrops(True)

        self.setup_ui()
        self.setup_event()
        self.setup_shortcut()
        self.setup_menu()

    # ----------override ----------

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        self.activateWindow()
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = list(map(Path, (u.toLocalFile() for u in event.mimeData().urls())))
        event.acceptProposedAction()

        if not paths:
            show_dialog_msg(g_i18n.UI_20261024_083900, level=2)
            return

        self._shelve_paths(paths)

    # ---------- event callbacks ----------

    @with_busy_cursor
    def _on_cover_image_pasted(self, data: bytes) -> None:
        ak = app_context.pinned_ak
        if not ak:
            return

        os.makedirs(ak.album_dir, exist_ok=True)
        dst = Path(ak.album_dir, COVER_FILENAME)
        dst.write_bytes(convert_to_png(data))
        if dst.stat().st_size >= MAX_COVER_FILESIZE:
            compress_png_file(dst)
        ak.clear_cache()
        app_context.pinned_ak_changed.emit()
        self.album_table_view.viewport().update()

    def _action_open_mdf(self) -> None:
        if not app_context.pinned_tk:
            return
        os.startfile(app_context.pinned_tk.theme_metadata_file)

    def _action_copy_mdf_name(self) -> None:
        if not app_context.pinned_tk:
            return
        pyperclip.copy(app_context.pinned_tk.theme_name)

    def _action_copy_mdf_path(self) -> None:
        if not app_context.pinned_tk:
            return
        pyperclip.copy(app_context.pinned_tk.theme_metadata_file)

    # ---------- helpers ----------

    def _shelve_paths(self, paths: list[Path]) -> None:
        ps = self.album_table_view.get_selected_ps()

        # if select 0 album
        if not ps:
            show_dialog_msg(g_i18n.UI_20260404_143700)
            return

        exts = set(p.suffix.lower() for p in paths)
        aks: list[AlbumKanban] = [app_context.pinned_tk.album_kanbans[p] for p in ps]

        # if select X album, drop X folder
        if all(p.is_dir() for p in paths) and len(paths) == len(aks):
            for p, ak in zip(paths, aks):
                src_files = [f for f in p.rglob("*") if f.suffix.lower() in AUDIO_EXTS]
                # if 0 tracks in album
                if not len(ak.album.tracks):
                    self._shelve_audios_without_track(src_files, ak)
                elif len(src_files) == len(ak.album.tracks):
                    self._shelve_audios(src_files, ak)                
            self.album_table_view.viewport().update()
            self.track_table_view.item_model.reset_model()
            return

        # if drop X image
        if exts.issubset(PILLOW_IMG_EXTS):
            # if select X album, drop 1 image
            if len(paths) == 1:
                [self._shelve_image(paths[0], ak) for ak in aks]
            # if select X album, drop X image
            elif len(paths) == len(ps):
                [self._shelve_image(*args) for args in zip(paths, aks)]
            else:
                show_dialog_msg(g_i18n.UI_20260404_143700)
                return
            self.album_table_view.viewport().update()
            self.cover_label.toggle_opacity(self.cover_label.opacity)
            return

        # if select 1 album, drop X aduio
        if exts.issubset(AUDIO_EXTS) and len(ps) == 1:
            track_ps = self.track_table_view.get_selected_ps()
            # if 0 tracks in album
            if not len(aks[0].album.tracks):
                self._shelve_audios_without_track(paths, aks[0])
            # if select 1 track, drop 1 audio
            elif len(paths) == 1 and len(track_ps) == 1:
                self._shelve_audio(paths[0], aks[0], track_ps[0])
            # if select 0 track, drop 1 audio
            elif len(paths) == 1 and len(aks[0].album.tracks) == 1:
                self._shelve_audio(paths[0], aks[0], 0)
            # if select Y track, drop X audio
            else:
                self._shelve_audios(paths, aks[0], track_ps)
            self.album_table_view.viewport().update()
            self.track_table_view.item_model.reset_model()
            return

        # invalid condition
        show_dialog_msg(g_i18n.UI_20260404_143700)

    @with_busy_cursor
    def _shelve_image(self, src: Path, ak: AlbumKanban) -> None:
        os.makedirs(ak.album_dir, exist_ok=True)
        dst = Path(ak.album_dir, COVER_FILENAME)
        dst.write_bytes(convert_to_png(src.read_bytes()))
        if dst.stat().st_size >= MAX_COVER_FILESIZE:
            compress_png_file(dst)
        ak.clear_cache()

    @with_busy_cursor
    def _shelve_audio(self, src: Path, ak: AlbumKanban, track_p: int) -> None:
        os.makedirs(ak.album_dir, exist_ok=True)
        dst = Path(ak.album_dir, track_stemnames(ak.album)[track_p] + src.suffix.lower())
        shutil.move(src, dst)
        ak.clear_cache()

    def _shelve_audios(self, src_files: list[Path], ak: AlbumKanban, track_ps: list[int] = []) -> None:
        os.makedirs(ak.album_dir, exist_ok=True)

        if not track_ps:
            track_ps = list(range(0, len(ak.album.tracks)))

        src_tracks = list(map(guess_track, src_files))
        dst_tracks = [ak.album.tracks[p] for p in track_ps]
        row_ind, col_ind, aver_similarity, _ = tracks_assignment(src_tracks, dst_tracks)

        dst_names = track_stemnames(ak.album)
        dst_names = [dst_names[p] for p in track_ps]

        _list = [f"{dst_names[c]}\n{Path(src_files[r]).name}" for r, c in zip(row_ind, col_ind)]
        dialog = ListCheckDialog(self, _list, f"Track -> File ({g_i18n.UI_20261024_083758.format(round(aver_similarity, 2))})")
        if dialog.exec() == QDialog.DialogCode.Rejected:
            return

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        for check, r, c in zip(dialog.check_results, row_ind, col_ind):
            if not check:
                continue
            src = src_files[r]
            dst = Path(ak.album_dir, dst_names[c] + src.suffix.lower())
            shutil.move(src, dst)
        QApplication.restoreOverrideCursor()

        ak.clear_cache()

    def _shelve_audios_without_track(self, src_files: list[Path], ak: AlbumKanban) -> None:
        src_files = list(sorted(src_files))
        tracks = tuple(map(guess_track, src_files))

        # assign tracknumber
        if not any(t.tracknumber for t in tracks):
            for i, t in enumerate(tracks):
                t.tracknumber = i + 1

        _list = [f"{t.tracknumber} {t.title}\n{f.name}" for t, f in zip(tracks, src_files)]
        dialog = ListCheckDialog(self, _list, f"Track -> File ({g_i18n.UI_20261024_083758.format(round(100, 2))})")
        if dialog.exec() == QDialog.DialogCode.Rejected:
            return

        track2file = dict(zip(tracks, src_files))

        # update AlbumKanban
        ak.album.tracks = tracks
        ak.album_dir = str(Path(ak.album_dir).with_name(album_stemname(ak.album)))
        ak.album_archive = str(Path(ak.album_archive).with_stem(album_stemname(ak.album)))
        ak.clear_cache()

        os.makedirs(ak.album_dir, exist_ok=True)

        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        for i, stem in enumerate(track_stemnames(ak.album)):
            src = track2file[ak.album.tracks[i]]
            dst = Path(ak.album_dir, stem + src.suffix.lower())
            shutil.move(src, dst)
        QApplication.restoreOverrideCursor()

        # save metadata file
        app_context.timer_save_pinned_tk_mdf.start()

