import hashlib
import itertools
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from src.core.basemodels import TrackMark
from src.core.cache import with_persistent_cache
from src.core.console import c_print, c_ask, create_progress, console
from src.core.i18n import g_i18n
from src.core.kanban import Kanban, MetadataState, ResourceState
from src.core.logger import logger
from src.core.storage import AUDIO_EXTS
from src.external import calculate_audio_md5, calculate_rar_audio_md5, require_libarchive, require_winrar, \
    require_ffmpeg
from src.operations.health_check import health_check
from src.utils import write_audio_tags, read_audio_tags, read_audio_cover

OPERATION_TITLE = g_i18n.OP_20251204_194420


cached_calculate_audio_md5 = lambda a: with_persistent_cache(calculate_audio_md5, os.path.normpath(a), 
                                                             extra_key=os.stat(a).st_mtime)
cached_calculate_rar_audio_md5 = lambda dstrar, filename: with_persistent_cache(calculate_rar_audio_md5, os.path.normpath(dstrar), filename, 
                                                                                extra_key=os.stat(dstrar).st_mtime)

_get_audio_cover_size = lambda audio: len(read_audio_cover(audio))
_get_audio_cover_size.__name__ = "_get_audio_cover_size"
cached_get_audio_cover_size = lambda audio: with_persistent_cache(_get_audio_cover_size, os.path.normpath(audio), extra_key=os.stat(audio).st_mtime)

_read_audio_st_tags = lambda audio: tuple(read_audio_tags(audio, standard=True).values())
_read_audio_st_tags.__name__ = "_read_audio_st_tags"
cached_read_audio_st_tags = lambda audio: with_persistent_cache(_read_audio_st_tags, os.path.normpath(audio), extra_key=os.stat(audio).st_mtime)


def _build_cache_audio(export_dir: Path, kanban: Kanban) -> None:
    params = list(itertools.chain.from_iterable(
        ((cached_calculate_audio_md5, f), (cached_get_audio_cover_size, f), (cached_read_audio_st_tags, f)) 
        for f in export_dir.rglob("*") if f.suffix.lower() in AUDIO_EXTS)
    )

    for ak in itertools.chain.from_iterable(tk.album_kanbans for tk in kanban.theme_kanbans):
        for t, p in zip(ak.album.tracks, ak.track_paths):
            if t.mark != TrackMark.FAVOURITE:
                continue
            args = (cached_calculate_rar_audio_md5, *p) if p[0] == ak.album_archive else \
                (cached_calculate_audio_md5, os.path.join(*p))
            params.append(args)

    with create_progress() as progress:
        task_id = progress.add_task(description="audio cache", total=len(params))

        executor = ThreadPoolExecutor()
        for args in params:
            future = executor.submit(*args)
            future.add_done_callback(lambda f: progress.advance(task_id))

        executor.shutdown()


def _check_favourites(kanban: Kanban) -> bool:
    missing_audios, missing_covers = [], []

    for ak in itertools.chain.from_iterable(tk.album_kanbans for tk in kanban.theme_kanbans):
        if ak.is_favourite and not MetadataState.COVER_EXIST in ak.metadata_state:
            missing_covers.append(ak.album_dir)
        missing_audios.extend(os.path.join(*p) for t, s, p in zip(ak.album.tracks, ak.track_resource_states, ak.track_paths) 
                            if t.mark == TrackMark.FAVOURITE and s == ResourceState.MISSING)

    if missing_audios or missing_covers:
        missing_audios and [c_print(f) for f in missing_audios] and c_print(g_i18n.OP_20251204_194427)
        missing_covers and [c_print(f) for f in missing_covers] and c_print(g_i18n.OP_20251204_194428)
        return False
    else:
        c_print(g_i18n.OP_20260128_092707)
        c_print(g_i18n.OP_20260128_092888)
        return True


def _get_eported_map(export_dir: Path, kanban: Kanban) -> dict[tuple[int, int, int], Path]:
    """
    :return exported_map: {(i, j, k): Path} 
                          the i theme_kanban, the j album_kanban, the k track
    """
    exported_map = {}

    for i, tk in enumerate(kanban.theme_kanbans):
        theme_export_dir = export_dir / os.path.relpath(tk.theme_resource_dir, kanban.resource_dir)
        if not theme_export_dir.is_dir():
            continue

        md52file = {cached_calculate_audio_md5(f): f for f in theme_export_dir.rglob("*") if f.suffix.lower() in AUDIO_EXTS}

        for j, ak in enumerate(tk.album_kanbans):
            for k, track in enumerate(ak.album.tracks):

                if track.mark != TrackMark.FAVOURITE:
                    continue

                p = ak.track_paths[k]
                md5 = cached_calculate_rar_audio_md5(*p) if p[0] == ak.album_archive else \
                    cached_calculate_audio_md5(os.path.join(*p))
                exported_map[(i, j, k)] = md52file.get(md5)

    return exported_map


def export_favourites() -> None:
    require_ffmpeg(ask_if_not_exist=True)
    require_winrar(ask_if_not_exist=True)
    require_libarchive(ask_if_not_exist=True)

    export_dir = c_ask(g_i18n.OP_20251204_194421, return_type=Path)

    check_result, kanban = health_check()
    if not check_result:
        return

    if not _check_favourites(kanban):
        return

    _build_cache_audio(export_dir, kanban)

    exported_map = _get_eported_map(export_dir, kanban)

    # delete dirty file
    exported = set(exported_map.values())
    dirty_files = [f for f in export_dir.rglob("*") if f.is_file() and f.suffix.lower() in AUDIO_EXTS and f not in exported]
    if dirty_files:
        [c_print(str(f)) for f in dirty_files]
        if c_ask(g_i18n.OP_20251204_194429, choices=["Y", "N"], default="Y")  == "Y":
            [f.unlink() for f in dirty_files]

    total = sum(1 for tk in kanban.theme_kanbans for ak in tk.album_kanbans for t in ak.album.tracks if t.mark == TrackMark.FAVOURITE)

    with create_progress() as progress:
        task_id = progress.add_task(description="export", total=total)

        for i, tk in enumerate(kanban.theme_kanbans):
            theme_export_dir = export_dir / os.path.relpath(tk.theme_resource_dir, kanban.resource_dir)
            theme_export_dir.mkdir(parents=True, exist_ok=True)

            for j, ak in enumerate(tk.album_kanbans):
                album = ak.album

                for k, track in enumerate(ak.album.tracks):
                    if track.mark != TrackMark.FAVOURITE:
                        continue

                    progress.advance(task_id)

                    src_path = ak.track_paths[k]
                    # strip tracknumber prefix
                    # "2. 風への誓い.mp3" -> "風への誓い.mp3"
                    dst_name = Path(src_path[1].split(" ", maxsplit=1)[1])
                    short_dst_path = Path(theme_export_dir, dst_name)
                    long_dst_path = Path(theme_export_dir, dst_name.with_stem(f"{dst_name.stem}_{hashlib.md5(album.album.encode()).hexdigest()}"))

                    exported_dst = exported_map.get((i, j, k))

                    if not exported_dst:
                        exported_dst = short_dst_path if not short_dst_path.is_file() else long_dst_path
                        exported_dst.write_bytes(ak.read_path_bytes(src_path))
                        write_audio_tags(exported_dst, ak.read_path_bytes(ak.cover_path), album.catalognumber, album.date, album.album, 
                                        str(track.tracknumber), track.title, track.artist)
                        console.log(g_i18n.OP_20251204_194423.format(exported_dst))
                        continue

                    if exported_dst not in (short_dst_path, long_dst_path):
                        new = short_dst_path if not short_dst_path.is_file() else long_dst_path
                        exported_dst.rename(new)
                        exported_dst = new

                    # rewrite audio metadata
                    src_tags = (album.catalognumber, album.date, album.album, str(track.tracknumber), track.title, track.artist)
                    dst_tags = cached_read_audio_st_tags(exported_dst)
                    if any((v1 and v1 != v2) for v1, v2 in zip(src_tags, dst_tags)) or cached_get_audio_cover_size(exported_dst) != ak.cover_file_stat.st_size:
                        logger.info(f"Metadata are not the same. {src_tags} {dst_tags}")
                        write_audio_tags(exported_dst, ak.read_path_bytes(ak.cover_path), album.catalognumber, album.date, album.album, 
                                        str(track.tracknumber), track.title, track.artist)
                        console.log(g_i18n.OP_20251204_194425.format(exported_dst))
                        continue

    c_print(g_i18n.OP_20251204_194432)

    # delete empty dir
    [d.rmdir() for d in reversed(list(filter(Path.is_dir, export_dir.rglob("*")))) if not os.listdir(d)]

