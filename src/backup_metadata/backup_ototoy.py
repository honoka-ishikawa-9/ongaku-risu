import itertools
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests

from src._backup_mdsource.raw_database import RawDatabase
from src.core.console import c_print, with_track, console
from src.core.logger import logger
from src.core.settings import g_settings
from src.external import init_pgdata, pg_ctl_start, pg_ctl_stop, pg_dump_database
from scrape_metadata.scrapers import OTOTOYScraper
from scrape_metadata.database import AlbumDatabase


def download_raw():
    # 加载数据库
    dbname = OTOTOYScraper.NAME
    raw_pgdata = g_settings.RAW_DATABASE_PGDATA
    [init_pgdata(raw_pgdata, port=RawDatabase.PORT), pg_ctl_start(raw_pgdata), RawDatabase.create_raw_database(dbname)]
    raw_db = RawDatabase(dbname)

    scraper = OTOTOYScraper()
    # 不使用缓存
    scraper.use_cache = False

    def _download_ids(_ids: list[str]) -> dict[str, str]:
        _dict = {"method": "get", "header": OTOTOYScraper._REQUEST_HEADERS}
        _list = [{"url": OTOTOYScraper.ALBUM_PAGE_URL.format(_id), **_dict} for _id in _ids]

        try:
            worker_resp = requests.post(WORKER_URL, json=_list)
            worker_resp = worker_resp.json()
        except Exception as e:
            logger.warning(f"Failed to parse response json. {worker_resp.text}")
            return

        inserts = zip(*[(i, d["text"]) for i, d in zip(_ids, worker_resp) if d["status_code"]!=-1])
        raw_db.insert_contents(*inserts)

    pool = ThreadPoolExecutor()

    while True:
        missing_ids = set(map(str, range(1, 3600000))) - set(raw_db.select_all_source_ids())
        if not missing_ids:
            break

        list(pool.map(_download_ids, itertools.batched(with_track(missing_ids, desc="download raw"), n=5), buffersize=8))

    pool.shutdown()

    # 备份数据库
    c_print("Backup raw database...")
    raw_dmpfile = Path(g_settings.TMP_DIRECTORY, f"{dbname}_raw.dmp")
    pg_dump_database(dbname, RawDatabase.PORT, raw_dmpfile)


def raw_to_album(raw_db: RawDatabase, album_db: AlbumDatabase) -> None:
    scraper = OTOTOYScraper()

    missing_ids = set(raw_db.select_all_source_ids()) - set(album_db.select_all_source_ids())
    if not missing_ids:
        return

    for _ids in itertools.batched(with_track(missing_ids, desc="raw to album"), n=100):
        content_dict = {i: c for i, c in zip(_ids, raw_db.select_contents(_ids))}
        # mock scraper
        scraper._get_page_content = lambda url: content_dict[url.split("/")[-1]]
        pairs = [(_id, scraper.get_album_from_cd(_id)) for _id in _ids]
        source_ids, albums = zip(*filter(lambda x: x[1], pairs))
        album_db.insert_albums(source_ids, albums)


if __name__ == "__main__":
    WORKER_URL = "https://scrape.piyoko.top"

    download_raw()





