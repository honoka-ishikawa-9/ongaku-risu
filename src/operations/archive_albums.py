import os
import shutil
from pathlib import Path

from src.core.console import c_print
from src.core.i18n import g_message
from src.core.kanban import Kanban
from src.core.settings import g_settings
from src.external import make_archive, archive_add

OPERATION_TITLE = g_message.OP_20251221_202001


def archive_albums() -> None:
    _ = input("Confirm to continue?")
    kanban = Kanban(g_settings.metadata_directory, g_settings.resource_directory)

    total = sum(1 for tk in kanban.theme_kanbans for ak in tk.album_kanbans if os.path.isdir(ak.album_dir))
    current = 0

    for tk in kanban.theme_kanbans:

        for ak in tk.album_kanbans:

            # 跳过 专辑目录 不存在
            if not os.path.isdir(ak.album_dir):
                continue

            current += 1

            # 清理 空的 专辑目录
            if not os.listdir(ak.album_dir):
                os.rmdir(ak.album_dir)
                continue

            # 文件夹下所有文件 替换进 归档文件
            if os.path.isfile(ak.album_archive):
                archive_add(ak.album_archive, list(Path(ak.album_dir).glob("*")))
            else:
                make_archive(ak.album_archive, ak.album_dir)
            shutil.rmtree(ak.album_dir)
            c_print(g_message.OP_20251221_202003.format(current, total, ak.album_dir, ak.album_archive))

        # 清理 空的 主题目录
        if os.path.isdir(tk.theme_resource_dir) and not os.listdir(tk.theme_resource_dir):
            os.rmdir(tk.theme_resource_dir)


if __name__ == "__main__":
    archive_albums()

