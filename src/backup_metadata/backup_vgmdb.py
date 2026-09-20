import itertools
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from src._backup_mdsource.raw_database import RawDatabase
from src.core.console import with_track, c_print
from src.core.i18n import g_message
from src.core.settings import g_settings
from src.external import init_pgdata, pg_ctl_start, pg_ctl_stop, pg_dump_database
from scrape_metadata.scrapers import VGMdbScraper
from scrape_metadata.database import AlbumDatabase
from src.utils import retry

OPERATION_TITLE = g_message.OP_20260312_145800


# cookies 30分钟 失效重试
@retry(100)
def _download_raw(raw_db: RawDatabase) -> None:
    scraper = VGMdbScraper()
    # 不使用缓存 因为 cookies 失效时页面内容空白
    scraper.use_cache = False
    scraper.init_cookies()

    missing_ids = set(map(str, range(1, int(scraper.get_latest_album_id())+1))) \
        - set(raw_db.select_all_source_ids())
    if not missing_ids:
        return

    pool = ThreadPoolExecutor()

    for _ids in itertools.batched(with_track(missing_ids, desc="download raw"), n=32):
        urls = list(map(scraper.ALBUM_PAGE_URL.format, _ids))
        contents = list(pool.map(scraper._get_page_content, urls))
        raw_db.insert_contents(_ids, contents)

    pool.shutdown()


def _raw_to_album(raw_db: RawDatabase, album_db: AlbumDatabase) -> None:
    scraper = VGMdbScraper()

    missing_ids = set(raw_db.select_all_source_ids()) - set(album_db.select_all_source_ids())
    if not missing_ids:
        return

    for _ids in itertools.batched(with_track(missing_ids, desc="raw to album"), n=100):
        content_dict = {i: c for i, c in zip(_ids, raw_db.select_contents(_ids))}
        # mock scraper
        scraper._get_page_content = lambda url: content_dict[url.split("/")[-1]]
        pairs = [(_id, a) for _id in _ids for a in scraper.get_albums_from_album(_id)]
        if not pairs:
            continue
        source_ids, albums = zip(*pairs)
        album_db.insert_albums(source_ids, albums)


def backup_vgmdb():
    # 加载数据库
    dbname = VGMdbScraper.NAME
    album_pgdata, raw_pgdata = g_settings.ALBUM_DATABASE_PGDATA, g_settings.RAW_DATABASE_PGDATA
    [init_pgdata(album_pgdata, port=AlbumDatabase.PORT), pg_ctl_start(album_pgdata), AlbumDatabase.create_album_database(dbname)]
    [init_pgdata(raw_pgdata, port=RawDatabase.PORT), pg_ctl_start(raw_pgdata), RawDatabase.create_raw_database(dbname)]
    album_db, raw_db = AlbumDatabase(dbname), RawDatabase(dbname)

    try:
        _download_raw(raw_db)
        c_print(g_message.OP_20260312_145804)

        _raw_to_album(raw_db, album_db)
        c_print(g_message.OP_20260312_145801)

        dmpfile = Path(g_settings.TMP_DIRECTORY, f"{dbname}.dmp")
        raw_dmpfile = Path(g_settings.TMP_DIRECTORY, f"{dbname} raw.dmp")
        pg_dump_database(dbname, AlbumDatabase.PORT, dmpfile)
        pg_dump_database(dbname, RawDatabase.PORT, raw_dmpfile)

        c_print(g_message.OP_20260312_145807.format(dmpfile))

    finally:
        pg_ctl_stop(album_pgdata)
        pg_ctl_stop(raw_pgdata)


if __name__ == "__main__":
    backup_vgmdb()


