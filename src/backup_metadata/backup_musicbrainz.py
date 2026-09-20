import os
import subprocess
from pathlib import Path
from typing import Generator

import orjson

from src.core.basemodels import Album
from src.core.console import c_print, c_ask, create_progress
from src.core.i18n import g_message
from src.core.settings import g_settings
from src.external import init_pgdata, pg_ctl_start, pg_ctl_stop, pg_dump_database
from scrape_metadata.database import AlbumDatabase
from scrape_metadata.scrapers.musicbrainz_scraper import MusicBrainzScraper

OPERATION_TITLE = g_message.OP_20251204_194120


def _read_musicbrainz_tar_dump(tar_file: str) -> Generator[str, None, None]:
    """
    --force-local   归档文件是本地路径
    -x              解压
    -O              解压到标准输出
    -f              指定路径
    """
    tar_exe = os.path.abspath(os.path.join("bin", "tar", "tar.exe"))
    tar_file = str(tar_file)
    x = os.path.basename(tar_file).split(".")[0]
    cmd = [tar_exe, "--force-local", "-xOf", tar_file, f"mbdump/{x}"]
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")

    for line in process.stdout:
        yield line


def _release_to_albums(recordings: dict, release: dict) -> list[Album]:
    for media in release["media"]:
        for track in media.get("tracks", []):
            track["recording"].update(recordings.get(track["recording"]["id"], {}))
    
    albums = MusicBrainzScraper._build_album_from_release(release)

    return albums


def _raw_to_album(recording_tar: Path, release_tar: Path, album_db: AlbumDatabase) -> None:
    recordings = {r["id"]: r for r in map(orjson.loads, _read_musicbrainz_tar_dump(recording_tar))}

    # 断点 续作 文件
    checkpoint_file = release_tar.parent / "checkpoint"
    checkpoint = int(checkpoint_file.read_text()) if checkpoint_file.exists() else -1

    with create_progress() as progress:
        task_id = progress.add_task(description="raw_to_album", total=None)

        rid_batch, album_batch = [], []
        for n, line in enumerate(_read_musicbrainz_tar_dump(release_tar)):

            # 跳过断点
            if n <= checkpoint:
                continue

            release = orjson.loads(line)

            albums = _release_to_albums(recordings, release)

            rid_batch.extend([release["id"]] * len(albums))
            album_batch.extend(albums)

            # 批量入库
            if len(rid_batch) > 1000:
                album_db.insert_albums(rid_batch, album_batch)
                progress.advance(task_id, len(rid_batch))
                rid_batch, album_batch = [], []
                # 更新 检查点
                checkpoint_file.write_text(str(n))


def backup_musicbrainz():
    parent_directory: Path = c_ask(g_message.OP_20251204_194122, return_type=Path)

    recording_tar, release_tar = parent_directory / "recording.tar.xz", parent_directory / "release.tar.xz"

    # 加载数据库
    dbname = MusicBrainzScraper.NAME
    pgdata = g_settings.ALBUM_DATABASE_PGDATA
    [init_pgdata(pgdata, port=AlbumDatabase.PORT), pg_ctl_start(pgdata), AlbumDatabase.create_album_database(dbname)]
    album_db = AlbumDatabase(dbname)

    try:
        _raw_to_album(recording_tar, release_tar, album_db)

        # 备份数据库
        dmpfile = Path(g_settings.TMP_DIRECTORY, f"{dbname}.dmp")
        pg_dump_database(dbname, AlbumDatabase.PORT, dmpfile)
        c_print(g_message.OP_20251204_194127.format(dmpfile))
    finally:
        pg_ctl_stop(pgdata)


if __name__ == "__main__":
    backup_musicbrainz()


