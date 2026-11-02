import os
import subprocess
from pathlib import Path
from typing import Generator

import orjson

from src.core.basemodels import Album
from src.core.console import c_ask, create_progress
from src.core.settings import g_settings
from src.core.cache import with_persistent_cache
from src.scrape_metadata.scrape_metadata import MUSICBRAINZ_PORT, ALBUM_DB_PGDATA
from src.scrape_metadata.album_database import AlbumDatabase
from src.scrape_metadata.scrapers.musicbrainz_scraper import MusicBrainzScraper


def _read_musicbrainz_tar_dump(tar_file ) -> Generator[str, None, None]:
    """
    --force-local   archive file is local even if it has a colon
    -x              extract files from an archive
    -O              extract files to standard output
    -f              use archive file or device ARCHIVE
    """
    _tar_exe = with_persistent_cache(c_ask, "Please input tar.exe full path")
    tar_file = str(tar_file)
    x = os.path.basename(tar_file).split(".")[0]
    cmd = [_tar_exe, "--force-local", "-xOf", tar_file, f"mbdump/{x}"]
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

    # recording task breakpoint
    breakpoint_file = release_tar.parent / "breakpoint"
    breakpoint = int(breakpoint_file.read_text()) if breakpoint_file.exists() else -1

    with create_progress() as progress:
        task_id = progress.add_task(description="raw_to_album", total=None)

        rid_batch, album_batch = [], []
        for n, line in enumerate(_read_musicbrainz_tar_dump(release_tar)):

            # skip to breakpoint
            if n <= breakpoint:
                continue

            release = orjson.loads(line)

            albums = _release_to_albums(recordings, release)

            rid_batch.extend([release["id"]] * len(albums))
            album_batch.extend(albums)

            # batch insert
            if len(rid_batch) > 1000:
                album_db.insert_albums(rid_batch, album_batch)
                progress.advance(task_id, len(rid_batch))
                rid_batch, album_batch = [], []
                # update breakpoint_file
                breakpoint_file.write_text(str(n))


if __name__ == "__main__":
    parent_directory: Path = c_ask("Please input the directory where the json-dumps is located", return_type=Path)

    recording_tar, release_tar = parent_directory / "recording.tar.xz", parent_directory / "release.tar.xz"

    album_db = AlbumDatabase(ALBUM_DB_PGDATA.format(MusicBrainzScraper.NAME), MUSICBRAINZ_PORT, MusicBrainzScraper.NAME)

    _raw_to_album(recording_tar, release_tar, album_db)

    album_db.close()



