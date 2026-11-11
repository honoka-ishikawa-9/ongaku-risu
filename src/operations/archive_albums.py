import os
import shutil
from pathlib import Path

from src.core.console import c_print, c_ask
from src.core.i18n import g_i18n
from src.core.kanban import Kanban
from src.core.settings import g_settings
from src.core.storage import ARCHIVE_EXTS
from src.external import make_archive, archive_add, require_libarchive, require_winrar

OPERATION_TITLE = g_i18n.OP_20251221_202001


def archive_albums() -> None:
    require_winrar(ask_if_not_exist=True)
    require_libarchive(ask_if_not_exist=True)

    arch_ext = c_ask(g_i18n.OP_20251221_202666, choices=ARCHIVE_EXTS, default=".rar")

    kanban = Kanban(g_settings.metadata_directory, g_settings.resource_directory)

    total = sum(1 for tk in kanban.theme_kanbans for ak in tk.album_kanbans if os.path.isdir(ak.album_dir))
    current = 0

    for tk in kanban.theme_kanbans:
        for ak in tk.album_kanbans:
            if not os.path.isdir(ak.album_dir):
                continue

            current += 1

            # delete empty dir
            if not os.listdir(ak.album_dir):
                os.rmdir(ak.album_dir)
                continue

            if os.path.isfile(ak.album_archive):
                archive_add(ak.album_archive, list(Path(ak.album_dir).glob("*")))
            else:
                ak.album_archive = str(Path(ak.album_archive).with_suffix(arch_ext))
                make_archive(ak.album_archive, ak.album_dir)

            shutil.rmtree(ak.album_dir)
            c_print(g_i18n.OP_20251221_202003.format(current, total, ak.album_dir, ak.album_archive))

        # delete empty dir
        if os.path.isdir(tk.theme_resource_dir) and not os.listdir(tk.theme_resource_dir):
            os.rmdir(tk.theme_resource_dir)


