import itertools
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from src._backup_mdsource.raw_database import RawDatabase
from src.core.console import c_print, with_track
from src.core.i18n import g_message
from src.core.settings import g_settings
from src.external import init_pgdata, pg_ctl_start, pg_ctl_stop, pg_dump_database
from scrape_metadata.scrapers import DojinMusicInfoScraper
from scrape_metadata.database import AlbumDatabase

OPERATION_TITLE = g_message.OP_20260312_145803


def _download_raw(raw_db: RawDatabase) -> None:
    scraper = DojinMusicInfoScraper()

    missing_ids = set(map(str, range(1, int(scraper.get_latest_cd_id())+1))) \
        - set(raw_db.select_all_source_ids())
    if not missing_ids:
        return

    pool = ThreadPoolExecutor()

    for _ids in itertools.batched(with_track(missing_ids, desc="download raw"), n=32):
        urls = list(map(scraper.CD_PAGE_URL.format, _ids))
        contents = list(pool.map(scraper._get_page_content, urls))
        raw_db.insert_contents(_ids, contents)

    pool.shutdown()


def _raw_to_album(raw_db: RawDatabase, album_db: AlbumDatabase) -> None:
    scraper = DojinMusicInfoScraper()

    missing_ids = set(raw_db.select_all_source_ids()) - set(album_db.select_all_source_ids())
    if not missing_ids:
        return

    for _ids in itertools.batched(with_track(missing_ids, desc="raw to album"), n=100):
        content_dict = {i: c for i, c in zip(_ids, raw_db.select_contents(_ids))}
        # mock scraper
        scraper._get_page_content = lambda url: content_dict[url.split("/")[-1]]
        pairs = list(filter(lambda x: x[1], [(_id, scraper.get_album_from_cd(_id)) for _id in _ids]))
        if not pairs:
            continue
        source_ids, albums = zip(*pairs)
        album_db.insert_albums(source_ids, albums)


def backup_dojinmusicinfo():
    # 加载数据库
    dbname = DojinMusicInfoScraper.NAME
    album_pgdata, raw_pgdata = g_settings.ALBUM_DATABASE_PGDATA, g_settings.RAW_DATABASE_PGDATA
    [init_pgdata(album_pgdata, port=AlbumDatabase.PORT), pg_ctl_start(album_pgdata), AlbumDatabase.create_album_database(dbname)]
    [init_pgdata(raw_pgdata, port=RawDatabase.PORT), pg_ctl_start(raw_pgdata), RawDatabase.create_raw_database(dbname)]
    album_db, raw_db = AlbumDatabase(dbname), RawDatabase(dbname)

    try:
        _download_raw(raw_db)
        c_print(g_message.OP_20260312_145805)

        _raw_to_album(raw_db, album_db)
        c_print(g_message.OP_20260312_145802)

        dmpfile = Path(g_settings.TMP_DIRECTORY, f"{dbname}.dmp")
        raw_dmpfile = Path(g_settings.TMP_DIRECTORY, f"{dbname} raw.dmp")
        pg_dump_database(dbname, AlbumDatabase.PORT, dmpfile)
        pg_dump_database(dbname, RawDatabase.PORT, raw_dmpfile)

        c_print(g_message.OP_20260312_145806.format(dmpfile))

    finally:
        pg_ctl_stop(album_pgdata)
        pg_ctl_stop(raw_pgdata)


if __name__ == "__main__":
    backup_dojinmusicinfo()





