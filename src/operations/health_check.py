import os
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from src.core.console import c_print, c_ask, create_progress, with_track
from src.core.i18n import g_message
from src.core.kanban import Kanban, cached_arch_list, cached_arch_stats
from src.core.settings import g_settings
from src.core.storage import MAX_COVER_FILESIZE
from src.external import compress_png_file, archive_read, archive_add


def _build_archive_cache() -> None:
    """
    为 resource_directory 目录下所有 .rar 文件建立 rar_list, rar_stats 方法缓存。
    """
    rar_files = list(Path(g_settings.resource_directory).rglob("*.rar"))
    if not rar_files:
        return

    with create_progress() as progress:
        task_id = progress.add_task(description="build archive cache", total=len(rar_files))

        executor = ThreadPoolExecutor()
        for f in rar_files:
            future = executor.submit(lambda f = f: [cached_arch_list(f), cached_arch_stats(f)])
            future.add_done_callback(lambda future: progress.advance(task_id))

        executor.shutdown()


def _check_cover_size(kanban: Kanban) -> bool:
    """
    检查所有 album_kanban 封面文件小于 MAX_COVER_SIZE 。
    """
    oversize_ps = [ak.cover_path 
                 for tk in kanban.theme_kanbans for ak in tk.album_kanbans
                 if ak.cover_file_stat and ak.cover_file_stat.st_size >= MAX_COVER_FILESIZE]

    if not oversize_ps:
        c_print("✅️ " + g_message.OP_20260128_092709)
        return True

    c_print([os.path.join(parent, name) for parent, name in oversize_ps])
    c_print(g_message.OP_20260128_092706)
    if not c_ask(g_message.OP_20260128_092708, default="Y") == "Y":
        return False

    for p in with_track(oversize_ps, desc="compress cover"):
        if os.path.isdir(p[0]):
            compress_png_file(os.path.join(*p))
            continue

        with tempfile.TemporaryDirectory() as tempdir:
            cover = os.path.join(tempdir, p[1])
            Path(cover).write_bytes(archive_read(*p))
            compress_png_file(cover)
            archive_add(p[0], [cover])

    c_print("✅️ " + g_message.OP_20260128_092710)
    return True


def _check_dirty_file(kanban: Kanban) -> bool:
    """
    检查 resource_directory 目录下所有文件都正确被看板识别。
    """
    aset = list(Path(g_settings.resource_directory).rglob("*"))
    aset.extend(os.path.join(p, n) for p in Path(g_settings.resource_directory).rglob("*.rar") for n in cached_arch_list(p))
    aset = set(map(str, aset))

    bset = []
    for tk in kanban.theme_kanbans:
        bset.append(tk.theme_resource_dir)
        for ak in tk.album_kanbans:
            bset.extend([ak.album_dir, ak.album_archive, *[os.path.join(*p) for p in [ak.cover_path, *ak.track_paths]]])
    bset = set(bset)

    min_level = min(p.count("\\") for p in bset) if bset else 0
    dirties = list(sorted(p for p in (aset - bset) if p.count("\\") >= min_level))

    if dirties:
        c_print(dirties)
        c_print(g_message.OP_20260128_092713)
        return False

    c_print("✅️ " + g_message.OP_20260128_092714)
    return True


def _check_album_stemname_unique(kanban: Kanban) -> bool:
    """
    检查 album stemname 唯一。
    """
    result = True
    for tk in kanban.theme_kanbans:
        counter = Counter(Path(ak.album_dir).name for ak in tk.album_kanbans)
        if any(v > 1 for v in counter.values()):
            result = False
            c_print(tk.theme_metadata_file)
            [c_print(" "*4 + g_message.OP_20260409_225400.format(k, v)) for k, v in counter.items() if v > 1]

    result and c_print("✅️ " + g_message.OP_20260409_225401)
    return result


def _check_album_links_exist(kanban: Kanban) -> bool:
    """
    检查 album.links 存在。
    """
    result = True
    for tk in kanban.theme_kanbans:
        nolinks = [Path(ak.album_dir).name for ak in tk.album_kanbans if not ak.album.links]
        if nolinks:
            result = False
            c_print(tk.theme_metadata_file)
            [c_print(" "*4 + g_message.OP_20260410_203800.format(n)) for n in nolinks]

    result and c_print("✅️ " + g_message.OP_20260410_203801)
    return result


def health_check() -> tuple[bool, Kanban]:
    c_print(g_message.OP_20260805_090000)

    result = True

    kanban = Kanban(g_settings.metadata_directory, g_settings.resource_directory)

    _build_archive_cache()

    result = _check_dirty_file(kanban) and result

    result = _check_cover_size(kanban) and result
    
    result = _check_album_stemname_unique(kanban) and result

    result = _check_album_links_exist(kanban) and result

    return result, kanban




if __name__ == "__main__":
    health_check()

