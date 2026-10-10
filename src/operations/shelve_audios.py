import functools
import shutil
from pathlib import Path

from src.core.basemodel_similarity import albums_assignment
from src.core.console import c_print, c_ask, create_progress, with_track
from src.core.i18n import g_message
from src.core.storage import AUDIO_EXTS, album_stemname, track_stemnames, load_albums_from_toml
from src.operations._common import analyze_album, analyze_track, interactively_match_albums

OPERATION_TITLE = g_message.OP_20251204_190036


def _shelve_audio(src_audio: Path, dst_dir: Path, dst_stemname: str, replace_same: bool) -> None:
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = Path(dst_dir, dst_stemname + src_audio.suffix.lower())

    # 跳过 源等于目标 
    if src_audio == dst:
        return

    # 跳过 源不存在
    if not src_audio.is_file():
        return

    # 源，目标 同级（同名）
    if dst.is_file():
        if replace_same:
            dst.unlink()
            shutil.move(src_audio, dst)
        else:
            src_audio.unlink()

    # 源有损，目标无损
    elif src_audio.suffix.lower() == ".mp3" and dst.with_suffix(".flac").is_file():
        src_audio.unlink()

    # 源无损，目标有损
    elif src_audio.suffix.lower() == ".flac" and (dst_lossy:= dst.with_suffix(".mp3")).is_file():
        shutil.move(src_audio, dst)
        dst_lossy.unlink()
    # 无目标资源
    else:
        shutil.move(src_audio, dst)


def _clean_no_audio_dir(parent_dir: Path) -> None:
    # 从下往上 删除 没有子孙音频文件的 目录
    for d in reversed(list(filter(Path.is_dir, parent_dir.rglob("*")))):
        if not [f for f in d.rglob("*") if f.suffix.lower() in AUDIO_EXTS]:
            shutil.rmtree(d)


def shelve_audios() -> None:
    metadata_file = c_ask(g_message.OP_20251204_190038, return_type=Path)
    audio_parent_dir = c_ask(g_message.OP_20251204_190039, return_type=Path)
    theme_parent_dir = c_ask(g_message.OP_20251204_190040, return_type=Path)

    theme_resource_dir = Path(theme_parent_dir, metadata_file.stem)

    # mock 缓存 analyze_track
    import src.operations._common
    cached_analyze_track = functools.cache(analyze_track)
    origin_analyze_track = src.operations._common.analyze_track
    src.operations._common.analyze_track = cached_analyze_track

    albums = load_albums_from_toml(metadata_file)
    # 有音频子文件的目录 认为是专辑目录
    audio_dirs = [d for d in audio_parent_dir.rglob("*")
                  if d.is_dir() 
                  and [f for f in d.glob("*") if f.suffix.lower() in AUDIO_EXTS]]
    audio_albums = list(map(analyze_album, with_track(audio_dirs, desc="analyze audios")))
    for a, d in zip(audio_albums, audio_dirs):
        a.links = (str(d),)

    # tracks 数量必须相同
    row_ind, col_ind, _, __ = albums_assignment(albums, audio_albums, filter_trackcount=True)
    a2candidates = {albums[r]: [audio_albums[c]] for r, c in zip(row_ind, col_ind)}
    matched = interactively_match_albums(a2candidates)

    replace_same = c_ask(g_message.OP_20251204_190044, choices=["Y", "N"], default="N") == "Y"

    with create_progress() as progress:
        task_id = progress.add_task(description="shelve audios", total=None)

        for r, c in zip(row_ind, col_ind):
            if not albums[r] in matched:
                continue

            album, audio_album, audio_dir = albums[r], audio_albums[c], audio_dirs[c]
            track2audio = {analyze_track(f): f for f in audio_dir.glob("*") if f.suffix.lower() in AUDIO_EXTS}
            album_dir = Path(theme_resource_dir, album_stemname(album))
            stemnames = track_stemnames(album)

            # 按 track 顺序入库
            for i in range(len(album.tracks)):
                _shelve_audio(track2audio[audio_album.tracks[i]], album_dir, stemnames[i], replace_same)
                progress.advance(task_id)

    if c_ask(g_message.OP_20260410_101600, choices=["Y", "N"], default="Y") == "Y":
        _clean_no_audio_dir(audio_parent_dir)

    src.operations._common.analyze_track = origin_analyze_track

    c_print(g_message.OP_20251204_190045)



if __name__ == "__main__":
    shelve_audios()












