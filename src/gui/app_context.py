"""
GUI Application Runtime Context
"""
import sys
import json
from pathlib import Path
from functools import cached_property
from typing import Optional

from PySide6.QtCore import QObject, Signal, QTimer, QUrl
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply

from src.core.kanban import Kanban, ThemeKanban, AlbumKanban
from src.gui.helpers import with_busy_cursor


executable = Path(sys.argv[0])

if executable.suffix == ".py":
    _ASSETS_DIRECTORY = "./assets"
else:
    _ASSETS_DIRECTORY = "./_internal/_assets"

_MDF_REPO_INFO_URL = "https://raw.githubusercontent.com/honoka-ishikawa-9/ongaku-metadata/main/track_mdf.json"


class _AppContext(QObject):

    kanban_changed = Signal()
    pinned_tk_changed = Signal()
    pinned_ak_changed = Signal()
    mdf_repo_info_changed = Signal()

    def __init__(self) -> None:
        super().__init__()

        self._kanban: Optional[Kanban] = None
        self._pinned_tk: Optional[ThemeKanban] = None
        self._pinned_ak: Optional[AlbumKanban] = None

        self._mdf_repo_info: list[tuple[str, int, str, str, str]] = []

        self.timer_save_pinned_tk_mdf = QTimer(self)
        """timer for pinned `ThemeKanban` `save_metadata_file` method"""

        self.timer_save_pinned_tk_mdf.setSingleShot(True)
        self.timer_save_pinned_tk_mdf.setInterval(8 * 1000)
        self.timer_save_pinned_tk_mdf.timeout.connect(lambda: self._pinned_tk and with_busy_cursor(self._pinned_tk.save_metadata_file)())

        # for mdf_repo_info network fetch
        # NOTE: QNetworkAccessManager construction may emit
        # "qt.core.qobject.connect: QObject::connect(QObject, Unknown): invalid nullptr parameter"
        # harmless and network requests still succeed
        self._network_access_manager = QNetworkAccessManager(self)

    def fetch_mdf_repo_info(self) -> None:
        request = QNetworkRequest(QUrl(_MDF_REPO_INFO_URL))
        reply = self._network_access_manager.get(request)
        reply.finished.connect(self._on_mdf_repo_info_reply)

    # ---------- kanban getter/setter ----------

    @property
    def kanban(self) -> Optional[Kanban]:
        return self._kanban

    @property
    def pinned_tk(self) -> Optional[ThemeKanban]:
        """pinned `ThemeKanban`"""
        return self._pinned_tk

    @property
    def pinned_ak(self) -> Optional[AlbumKanban]:
        """pinned `AlbumKanban`"""
        return self._pinned_ak

    @kanban.setter
    def kanban(self, v: Optional[Kanban]) -> None:
        self.pinned_tk = None
        self._kanban = v
        self.kanban_changed.emit()

    @pinned_tk.setter
    def pinned_tk(self, v: Optional[ThemeKanban]) -> None:
        """pinned `ThemeKanban`"""
        self.pinned_ak = None

        # save mdf immediately
        if self.timer_save_pinned_tk_mdf.isActive() and self._pinned_tk:
            self.timer_save_pinned_tk_mdf.stop()
            self._pinned_tk.save_metadata_file()

        if hasattr(self, "pinned_tk_p"):
            del self.pinned_tk_p

        self._pinned_tk = v
        self.pinned_tk_changed.emit()

    @pinned_ak.setter
    def pinned_ak(self, v: Optional[AlbumKanban]) -> None:
        """pinned `AlbumKanban`"""
        if hasattr(self, "pinned_ak_p"):
            del self.pinned_ak_p

        self._pinned_ak = v
        self.pinned_ak_changed.emit()

    # ---------- kanban derived property ----------

    @cached_property
    def pinned_tk_p(self) -> Optional[int]:
        """pinned `ThemeKanban` index"""
        if self._kanban is None or self._pinned_tk is None:
            return None
        return self._kanban.theme_kanbans.index(self._pinned_tk)

    @cached_property
    def pinned_ak_p(self) -> Optional[int]:
        """pinned `AlbumKanban` index"""
        if self._kanban is None or self._pinned_tk is None or self._pinned_ak is None:
            return None
        return self._pinned_tk.album_kanbans.index(self._pinned_ak)

    # ---------- mdf_repo_info getter/setter ----------

    @property
    def mdf_repo_info(self) -> list[tuple[str, int, str, str, str]]:
        """[("rel_path", "albums_num", "author", "date", "description"), ...]"""
        return self._mdf_repo_info

    @mdf_repo_info.setter
    def mdf_repo_info(self, v: list[tuple[str, int, str, str, str]]) -> None:
        """[("rel_path", "albums_num", "author", "date", "description"), ...]"""
        self._mdf_repo_info = v
        self.mdf_repo_info_changed.emit()

    # ---------- helpers ----------

    def _on_mdf_repo_info_reply(self) -> None:
        # sender(): returns a pointer to the object that sent the signal
        reply = self.sender()
        if not isinstance(reply, QNetworkReply):
            return
        reply.deleteLater()
        if reply.error() != QNetworkReply.NetworkError.NoError:
            return
        try:
            data: dict = json.loads(bytes(reply.readAll()).decode("utf-8"))
            # remove timezone info
            self.mdf_repo_info = [(k, v[0], v[1], v[2][:-6].replace("T", " "), v[3]) for k, v in data.items()]
        except Exception:
            pass


app_context = _AppContext()






