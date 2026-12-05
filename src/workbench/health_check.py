import os
import pickle
import sys
import time
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

executable = Path(sys.argv[0])

# change the current working directory
# and append path for import
if executable.suffix == ".py":
    sys.path[0] = os.environ["PYTHONPATH"] = str(Path(__file__).parent.parent.parent)
    os.chdir(Path(__file__).parent.parent.parent)
else:
    os.chdir(executable.parent)

from src.core.console import c_print, c_ask, create_progress, with_track
from src.core.i18n import g_i18n
from src.core.kanban import Kanban, cached_arch_stats
from src.core.settings import g_settings
from src.core.storage import MAX_COVER_FILESIZE, ARCHIVE_EXTS
from src.external import compress_png_file, read_archive, add_to_archive, require_7z, require_winrar, require_pngquant
from src.utils import read_keyboard
from src.core.logger import init_logger
from src.update import confirm_update


def _build_archive_cache() -> None:
    """
    Create a cache of `arch_stats` and other functions 
    for all archive files in the `resource_directory`.
    """
    arch_files = [f for f in Path(g_settings.resource_directory).rglob("*") if f.suffix.lower() in ARCHIVE_EXTS]
    if not arch_files:
        return

    if any(f.suffix.lower() == ".rar" for f in arch_files):
        require_winrar(ask_if_not_exist=True)
    if any(f.suffix.lower() == ".7z" for f in arch_files):
        require_7z(ask_if_not_exist=True)

    with create_progress() as progress:
        task_id = progress.add_task(description="archive cache", total=len(arch_files))

        executor = ThreadPoolExecutor()
        for f in arch_files:
            future = executor.submit(cached_arch_stats, f)
            future.add_done_callback(lambda future: progress.advance(task_id))

        executor.shutdown()


def _check_cover_size(kanban: Kanban) -> bool:
    """
    Check that all album cover files are smaller than `MAX_COVER_SIZE`.
    """
    oversize_ps = [ak.cover_path 
                   for tk in kanban.theme_kanbans for ak in tk.album_kanbans
                   if ak.cover_file_stat and ak.cover_file_stat.st_size >= MAX_COVER_FILESIZE]

    if not oversize_ps:
        c_print(g_i18n.CLI_20260128_092709)
        return True

    [c_print(os.path.join(parent, name)) for parent, name in oversize_ps]
    c_print(g_i18n.CLI_20260128_092706)
    if not c_ask(g_i18n.CLI_20260128_092708, default="Y") == "Y":
        return False

    for p in with_track(oversize_ps, desc="compress cover"):
        if os.path.isdir(p[0]):
            compress_png_file(os.path.join(*p))
            continue

        with tempfile.TemporaryDirectory() as tempdir:
            cover = os.path.join(tempdir, p[1])
            Path(cover).write_bytes(read_archive(*p))
            compress_png_file(cover)
            add_to_archive(p[0], [cover])

    c_print(g_i18n.CLI_20260128_092710)
    return True


def _check_dirty_file(kanban: Kanban) -> bool:
    """
    Check that all files in the `resource_directory` are correctly recognized by `Kanban`.
    """
    aset = list(map(str, Path(g_settings.resource_directory).rglob("*")))
    arch_files = [f for f in Path(g_settings.resource_directory).rglob("*") if f.suffix.lower() in ARCHIVE_EXTS]
    aset.extend(os.path.join(p, n) for p in arch_files for n in cached_arch_stats(p))
    aset = set(aset)

    bset = []
    for tk in kanban.theme_kanbans:
        bset.append(tk.theme_resource_dir)
        for ak in tk.album_kanbans:
            bset.extend([ak.album_dir, ak.album_archive, *[os.path.join(*p) for p in [ak.cover_path, *ak.track_paths]]])
    bset = set(bset)

    min_level = min(p.count("\\") for p in bset) if bset else 0
    dirties = list(sorted(p for p in (aset - bset) if p.count("\\") >= min_level))

    if not dirties:
        c_print(g_i18n.CLI_20260128_092714)
        return True

    list(map(c_print, dirties))
    c_print(g_i18n.CLI_20260128_092713)
    return False


def _check_album_stemname_unique(kanban: Kanban) -> bool:
    """
    Check album stemname unique.
    """
    result = True
    for tk in kanban.theme_kanbans:
        counter = Counter(Path(ak.album_dir).name for ak in tk.album_kanbans)
        if any(v > 1 for v in counter.values()):
            result = False
            c_print(tk.theme_metadata_file)
            [c_print(" "*4 + g_i18n.CLI_20260409_225400.format(k, v)) for k, v in counter.items() if v > 1]

    result and c_print(g_i18n.CLI_20260409_225401)
    not result and c_print(g_i18n.CLI_20260409_225500)
    return result


def _check_album_links_exist(kanban: Kanban) -> bool:
    """
    Check all album has links.
    """
    result = True
    for tk in kanban.theme_kanbans:
        nolinks = [Path(ak.album_dir).name for ak in tk.album_kanbans if not ak.album.links]
        if nolinks:
            result = False
            c_print(tk.theme_metadata_file)
            [c_print(" "*4 + g_i18n.CLI_20260410_203800.format(n)) for n in nolinks]

    result and c_print(g_i18n.CLI_20260410_203801)
    not result and c_print(g_i18n.CLI_20260409_225508)
    return result


def health_check() -> tuple[bool, Kanban]:
    require_pngquant(ask_if_not_exist=True)

    c_print(g_i18n.CLI_20260805_090000)

    result = True

    kanban = Kanban(g_settings.metadata_directory, g_settings.resource_directory)

    _build_archive_cache()
    time.sleep(0.5)

    result = _check_dirty_file(kanban) and result
    time.sleep(0.5)

    result = _check_cover_size(kanban) and result
    time.sleep(0.5)
    
    result = _check_album_stemname_unique(kanban) and result
    time.sleep(0.5)

    result = _check_album_links_exist(kanban) and result
    time.sleep(0.5)

    if not result:
        c_print(g_i18n.CLI_20260805_090001)
        read_keyboard()

    return result, kanban


if __name__ == "__main__":
    init_logger("health_check", g_settings.log_level)

    confirm_update(silent=True)
    result, kanban = health_check()
    if result:
        Path("./tmp").mkdir(exist_ok=True, parents=True)
        Path("./tmp/kanban").write_bytes(pickle.dumps(kanban))
        sys.exit(0)
    else:
        sys.exit(999)


