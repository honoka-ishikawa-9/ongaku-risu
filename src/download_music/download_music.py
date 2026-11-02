
import itertools
from datetime import datetime
from pathlib import Path
from typing import Literal
from concurrent.futures import ThreadPoolExecutor

import requests

from src.core.basemodel_similarity import date_str_to_int, extract_track_titles
from src.core.basemodels import Album
from src.core.console import c_print, c_ask, with_track, console, create_progress
from src.core.logger import logger
from src.core.i18n import g_i18n
from src.core.settings import g_settings, SETTINGS_FILE
from src.core.storage import dump_albums_to_toml, load_albums_from_toml, album_stemname, track_stemnames
from src.external import pg_ctl_start, is_pgdata_inited, is_postgres_running
from src.operations._common import interactively_match_albums
from src.scrape_metadata.scrapers import (VGMdbScraper, MusicBrainzScraper, DojinMusicInfoScraper, LastFMScraper,
                          QQMusicScraper, NeteaseCloudMusicScraper, AppleMusicScraper, VocaDBScraper)
from src.scrape_metadata.album_database import AlbumDatabase
from src.download_music.shiqianjiang_music_source import handle_get_music_url


def _download_qqmusic(urls: list[str], save_dir: Path) -> None:
    urls = [u for u in urls if u.startswith(QQMusicScraper.PAGE_ROOT_URL)]
    if not urls:
        return

    scraper = QQMusicScraper()

    a_ids = []
    for url in with_track(urls, desc=f"parse {scraper.NAME} url"):
        if "/albumDetail/" in url:
            a_ids.append(url.split("/albumDetail/")[1].split("/")[0])
        elif "/singer/" in url:
            singer_id = url.split("/")[-1]
            a_ids.extend(scraper.get_album_ids_from_singer(singer_id))
    a_ids = list(set(a_ids))

    for a_id in a_ids:
        song_mids, album = scraper.get_album_from_album(a_id)
        album_dir = save_dir / album_stemname(album)
        track_stems = track_stemnames(album)

        with create_progress() as progress:
            task_id = progress.add_task(description=album.album, total=len(song_mids))

            executor = ThreadPoolExecutor()
            for song_mid, stem in zip(song_mids, track_stems):
                future = executor.submit(_process_a_song, "tx", song_mid, album_dir, stem)
                future.add_done_callback(lambda f: progress.advance(task_id))

            executor.shutdown()


def _process_a_song(source: Literal["tx", "wy", "kg"], song_info: str, album_dir: Path, stemname: str) -> None:
    song_url = ""
    for quality in ("flac", "320k", "128k"):
        try:
            song_url = handle_get_music_url(source, song_info, quality)
            break
        except Exception as e:
            logger.info(f"{source, song_info, quality}: {e}")

    if not song_url:
        console.log(g_i18n.OP_20261102_202804.format(stemname))

    ext = ".flac" if quality == "flac" else ".mp3"

    album_dir.mkdir(parents=True, exist_ok=True)
    Path(album_dir, stemname + ext).write_bytes(requests.get(song_url).content)
    console.log(g_i18n.OP_20261102_202803.format(stemname))


def download_music():
    input_urls = c_ask(g_i18n.OP_20261102_202800, return_type=str, markup=True)
    save_dir = c_ask(g_i18n.OP_20261102_202801, return_type=Path)

    urls = list(map(str.strip, input_urls.split()))
    _funcs = [_download_qqmusic, ]
    [func(urls, save_dir) for func in _funcs]


if __name__ == "__main__":
    download_music()





