import functools
import os
import shutil
from pathlib import Path

from src.core.basemodel_similarity import albums_assignment
from src.core.console import c_print, c_ask, create_progress, with_track
from src.core.i18n import g_i18n
from src.core.kanban import ThemeKanban, AlbumKanban, ResourceState
from src.core.settings import g_settings, SETTINGS_FILE
from src.core.storage import AUDIO_EXTS, COVER_FILENAME, MAX_COVER_FILESIZE
from src.workbench._common import guess_album, guess_track, interactively_match_albums
from src.external import compress_png_file
from src.utils import convert_to_png, PILLOW_IMG_EXTS


OPERATION_TITLE = g_i18n.CLI_20251204_190036


def _shelve_one_audio(src_audio: Path, ak: AlbumKanban, i: int, replace_same: bool) -> None:
    os.makedirs(ak.album_dir, exist_ok=True)

    if src_audio.suffix.lower() == ".mp3" and ak.track_resource_states[i] == ResourceState.LOSSLESS:
        src_audio.unlink()
        return

    x = (src_audio.suffix.lower(), ak.track_resource_states[i])
    if not replace_same and x in [(".mp3", ResourceState.LOSSY), (".flac", ResourceState.LOSSLESS)]:
        src_audio.unlink()
        return

    dst = Path(*ak.track_paths[i])

    # when re-shelve_audios
    if src_audio.absolute() == dst.absolute():
        return

    dst.is_file() and dst.unlink()

    shutil.move(src_audio, dst.with_suffix(src_audio.suffix))


def _shelve_cover(audio_dir: Path, ak: AlbumKanban) -> None:
    if audio_dir.absolute() == Path(ak.album_dir):
        return

    # search cover image file
    imgs = [p for p in audio_dir.rglob("*") if p.suffix.lower() in PILLOW_IMG_EXTS]
    if not imgs:
        return

    cover_file = None
    if len(imgs) == 1:
        cover_file = imgs[0]
    if not cover_file:
        cover_file = next((p for p in imgs if p.stem.lower() == "cover"), None)
    if not cover_file:
        cover_file = next((p for p in sorted(imgs) if p.stem.lower().startswith("cover")), None)
    if not cover_file:
        cover_file = next((p for p in sorted(imgs) if "cover" in p.stem.lower()), None)

    if not cover_file:
        return

    # shelve cover image
    os.makedirs(ak.album_dir, exist_ok=True)
    dst = Path(ak.album_dir, COVER_FILENAME)

    if ak.cover_file_stat and ak.cover_file_stat.st_size > cover_file.stat().st_size:
        return

    dst.write_bytes(convert_to_png(cover_file.read_bytes()))
    if dst.stat().st_size >= MAX_COVER_FILESIZE:
        compress_png_file(dst)


def _clean_no_audio_dir(parent_dir: Path) -> None:
    # from bottom to top, delete directories without descendant audio files
    for d in reversed(list(filter(Path.is_dir, parent_dir.rglob("*")))):
        if not [f for f in d.rglob("*") if f.suffix.lower() in AUDIO_EXTS]:
            shutil.rmtree(d)


def shelve_audios() -> None:
    if (not g_settings.metadata_directory or not g_settings.resource_directory
        or not os.path.isdir(g_settings.metadata_directory)):
        c_print(g_i18n.CLI_20251204_190999.format(SETTINGS_FILE.absolute()))
        return

    theme_name = c_ask(g_i18n.CLI_20251204_190038)

    mdf = next((f for f in Path(g_settings.metadata_directory).rglob(f"*.toml") if f.stem == theme_name), None)

    if not mdf:
        c_print(g_i18n.CLI_20251204_190777)
        return

    tk = ThemeKanban(str(mdf), 
                     os.path.join(g_settings.resource_directory, mdf.relative_to(g_settings.metadata_directory).with_suffix("")))
    albums = [ak.album for ak in tk.album_kanbans]

    audio_parent_dir = c_ask(g_i18n.CLI_20251204_190039, return_type=Path)

    # mock 
    # cache analyze_track
    import workbench._common
    cached_analyze_track = functools.cache(guess_track)
    origin_analyze_track = workbench._common.guess_track
    workbench._common.guess_track = cached_analyze_track

    # directory with audio files is considered an album directory
    audio_dirs = [d for d in audio_parent_dir.rglob("*")
                  if d.is_dir() 
                  and [f for f in d.glob("*") if f.suffix.lower() in AUDIO_EXTS]]
    audio_albums = list(map(guess_album, with_track(audio_dirs, desc="analyze audios")))
    for a, d in zip(audio_albums, audio_dirs):
        a.links = (str(d),)

    # tracks count must be equal
    row_ind, col_ind, _, __ = albums_assignment(albums, audio_albums, filter_trackcount=True)
    a2candidates = {albums[r]: [audio_albums[c]] for r, c in zip(row_ind, col_ind)}
    matched = interactively_match_albums(a2candidates)

    shelve_cover = c_ask(g_i18n.CLI_20260410_101444, choices=["Y", "N"], default="N") == "Y"
    replace_same = c_ask(g_i18n.CLI_20251204_190044, choices=["Y", "N"], default="N") == "Y"

    with create_progress() as progress:
        task_id = progress.add_task(description="shelve audios", total=None)

        for r, c in zip(row_ind, col_ind):
            if not albums[r] in matched:
                continue

            ak, album, audio_album, audio_dir = tk.album_kanbans[r], albums[r], audio_albums[c], audio_dirs[c]
            track2audio = {guess_track(f): f for f in audio_dir.glob("*") if f.suffix.lower() in AUDIO_EXTS}

            shelve_cover and _shelve_cover(audio_dir, ak)

            for i in range(len(album.tracks)):
                _shelve_one_audio(track2audio[audio_album.tracks[i]], ak, i, replace_same)
                progress.advance(task_id)

    if c_ask(g_i18n.CLI_20260410_101600, choices=["Y", "N"], default="Y") == "Y":
        _clean_no_audio_dir(audio_parent_dir)

    workbench._common.guess_track = origin_analyze_track

    c_print(g_i18n.CLI_20251204_190045)













