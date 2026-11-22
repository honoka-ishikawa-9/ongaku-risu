import os
import sys
import requests
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from pathlib import Path
from typing import Literal

executable = Path(sys.argv[0])

# change the current working directory
# and append path for import
if executable.suffix == ".py":
    sys.path[0] = os.environ["PYTHONPATH"] = str(executable.parent.parent.parent)
    os.chdir(Path(__file__).parent.parent.parent)
else:
    os.chdir(executable.parent)

from src.core.console import c_ask, with_track, console, create_progress
from src.core.i18n import g_i18n
from src.core.settings import g_settings, save_g_settings
from src.core.logger import init_logger, logger
from src.core.storage import album_stemname, track_stemnames
from src.standalones.download_qqmusic.shiqianjiang_music_source import handle_get_music_url
from src.scrapers import QQMusicScraper, NeteaseCloudMusicScraper

OPERATION_TITLE = g_i18n.CLI_20260307_107005


def _download_neteasecloudmusic(urls: list[str], save_dir: Path) -> None:
    urls = [u for u in urls if u.startswith(NeteaseCloudMusicScraper.PAGE_ROOT_URL)]
    if not urls:
        return

    scraper = NeteaseCloudMusicScraper()

    a_ids = []
    for url in with_track(urls, desc=f"parse {scraper.NAME} url"):
        if "/#/album" in url:
            a_ids.append(url.split("?id=")[1].split("/")[0])
        elif "/#/artist" in url:
            artist_id = url.split("?id=")[1].split("/")[0]
            a_ids.extend(scraper.get_album_ids_by_artist_id(artist_id))

    a_ids = list(set(a_ids))

    for a_id in a_ids:
        album, song_ids, best_qualities = scraper.get_album_by_album_id_v2(a_id)
        album_dir = save_dir / album_stemname(album)
        track_stems = track_stemnames(album)

        with create_progress() as progress:
            task_id = progress.add_task(description=album.album, total=len(song_ids))

            executor = ThreadPoolExecutor()
            for song_id, quality, stem in zip(song_ids, best_qualities, track_stems):
                future = executor.submit(_process_one_song, "wy", song_id, quality, album_dir, stem)
                future.add_done_callback(lambda f: progress.advance(task_id))

            executor.shutdown()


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
            a_ids.extend(scraper.get_album_ids_by_singer_mid(singer_id))

    a_ids = list(set(a_ids))

    for a_id in a_ids:
        album, song_mids, best_qualities = scraper.get_album_by_album_mid_v2(a_id)
        album_dir = save_dir / album_stemname(album)
        track_stems = track_stemnames(album)

        with create_progress() as progress:
            task_id = progress.add_task(description=album.album, total=len(song_mids))

            executor = ThreadPoolExecutor()
            for song_mid, quality, stem in zip(song_mids, best_qualities, track_stems):
                future = executor.submit(_process_one_song, "tx", song_mid, quality, album_dir, stem)
                future.add_done_callback(lambda f: progress.advance(task_id))

            executor.shutdown()


def _process_one_song(source: Literal["tx", "wy", "kg"], song_info: str, quality: str, album_dir: Path, stemname: str) -> None:
    if not quality:
        console.log(g_i18n.CLI_20261102_202804.format(stemname))
        return

    song_url = ""
    try:
        song_url = handle_get_music_url(source, song_info, quality)
        logger.info(f"{source, song_info, quality}: {song_url}")
    except Exception as e:
        logger.info(f"{source, song_info, quality}: {e}")

    if not song_url:
        console.log(g_i18n.CLI_20261102_202804.format(stemname))
        return

    ext = ".flac" if quality == "flac" else ".mp3"

    album_dir.mkdir(parents=True, exist_ok=True)
    Path(album_dir, stemname + ext).write_bytes(requests.get(song_url).content)
    console.log(g_i18n.CLI_20261102_202803.format(stemname))


def download_music():
    input_urls = c_ask(g_i18n.CLI_20261102_202800, return_type=str, markup=True)
    save_dir = c_ask(g_i18n.CLI_20261102_202801, default=Path("./tmp"), return_type=Path)
    if not g_settings.shiqianjiang_api_key:
        g_settings.shiqianjiang_api_key = c_ask(g_i18n.CLI_20261102_202802)
        save_g_settings()

    urls = list(map(str.strip, input_urls.split()))
    _funcs = [_download_qqmusic, _download_neteasecloudmusic]
    [func(urls, save_dir) for func in _funcs]



if __name__ == "__main__":
    init_logger("download_music", g_settings.log_level)

    download_music()
