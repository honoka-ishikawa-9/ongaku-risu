import itertools
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from src.backup_metadata.raw_database import RawDatabase
from src.core.console import with_track
from src.core.settings import g_settings
from src.scrape_metadata.scrapers import DojinMusicInfoScraper
from src.scrape_metadata.album_database import AlbumDatabase


def _download_pages(raw_db: RawDatabase) -> None:
    scraper = DojinMusicInfoScraper()

    missing_ids = set(map(str, range(1, int(scraper.get_latest_cd_id())+1))) - set(raw_db.select_source_ids())
    if not missing_ids:
        return

    pool = ThreadPoolExecutor()

    for _ids in itertools.batched(with_track(missing_ids, desc="download pages"), n=32):
        urls = list(map(scraper.CD_PAGE_URL.format, _ids))
        contents = list(pool.map(scraper._get_page_content, urls))
        raw_db.insert_contents(_ids, contents)

    pool.shutdown()


def _raw_to_album(raw_db: RawDatabase, album_db: AlbumDatabase) -> None:
    scraper = DojinMusicInfoScraper()

    missing_ids = set(raw_db.select_source_ids()) - set(album_db.select_source_ids())
    if not missing_ids:
        return

    for _ids in itertools.batched(with_track(missing_ids, desc="raw to album"), n=100):
        content_dict = {i: c for i, c in zip(_ids, raw_db.select_contents_by_source_ids(_ids))}
        # mock scraper
        scraper._get_page_content = lambda url: content_dict[url.split("/")[-1]]
        pairs = list(filter(lambda x: x[1], [(_id, scraper.get_album_from_cd(_id)) for _id in _ids]))
        if not pairs:
            continue
        source_ids, albums = zip(*pairs)
        album_db.insert_albums(source_ids, albums)


if __name__ == "__main__":
    raw_db = RawDatabase(Path(g_settings.TMP_DIRECTORY, f"raw_{DojinMusicInfoScraper.NAME}"), 55433, DojinMusicInfoScraper.NAME)
    _download_pages(raw_db)

    album_db = AlbumDatabase(g_settings.ALBUM_DB_PGDATA, g_settings.ALBUM_DB_PGPORT, DojinMusicInfoScraper.NAME)
    _raw_to_album(raw_db, album_db)

    raw_db.close()
    album_db.close()





