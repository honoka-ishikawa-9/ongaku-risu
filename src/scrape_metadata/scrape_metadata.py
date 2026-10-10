import itertools
from datetime import datetime
from pathlib import Path

from src.core.basemodel_similarity import date_str_to_int, extract_track_titles
from src.core.basemodels import Album
from src.core.console import c_print, c_ask, with_track
from src.core.i18n import g_message
from src.core.settings import g_settings
from src.core.storage import dump_albums_to_toml, load_albums_from_toml
from src.external import pg_ctl_start, is_pgdata_inited, is_postgres_running
from src.operations._common import interactively_match_albums
from src.scrape_metadata.scrapers import (VGMdbScraper, MusicBrainzScraper, DojinMusicInfoScraper, LastFMScraper,
                          QQMusicScraper, NeteaseCloudMusicScraper, AppleMusicScraper, VocaDBScraper)
from src.scrape_metadata.album_database import AlbumDatabase

OPERATION_TITLE = g_message.OP_20260307_103500


def _scrape_vgmdb(urls: list[str], existing_albums: list[Album]) -> list[Album]:
    urls = [u for u in urls if u.startswith(VGMdbScraper.ROOT_URL)]
    if not urls:
        return []

    if not all([VGMdbScraper.headers, VGMdbScraper.cookies]):
        curl_json = c_ask(g_message.OP_20260811_083100)
        VGMdbScraper.set_cookies_from_curl_json(curl_json)

    scraper = VGMdbScraper()

    # 获取 album ids
    a_ids = []
    for url in with_track(urls, desc=f"parse {scraper.NAME} url"):
        if "/album/" in url:
            a_ids.append(url.split("/album/")[1].split("/")[0])
        elif "/product/" in url:
            product_id = url.split("/")[-1]
            a_ids.extend(scraper.get_album_ids_from_product(product_id))
        elif "/artist/" in url:
            artist_id = url.split("/")[-1]
            a_ids.extend(scraper.get_album_ids_from_artist(artist_id))
        elif "/search?" in url:
            a_ids.extend(scraper.get_album_ids_from_search_page(url))

    # 过滤 已存在 的 album ids
    existing_a_ids = [link.split("/")[-1] for a in existing_albums for link in a.links if link.startswith(VGMdbScraper.ROOT_URL)]
    a_ids = list(set(a_ids) - set(existing_a_ids))

    if not a_ids:
        return []

    # 开始 获取 元数据
    database = None
    if is_postgres_running(g_settings.ALBUM_DB_PGDATA) and VGMdbScraper.NAME in AlbumDatabase.list_album_databases():
        database = AlbumDatabase(VGMdbScraper.NAME)

    new_albums = []
    for a_id in with_track(a_ids, desc=f"scrape {scraper.NAME}"):
        if database:
            albums = database.select_albums(filter_source_id=a_id) or scraper.get_albums_from_album(a_id)
        else:
            albums = scraper.get_albums_from_album(a_id)
        new_albums.extend(albums)

    return new_albums


def _patch_vgmdb_albums(albums: list[Album]) -> None:
    # 搜索相似 album 
    pg_ctl_start(g_settings.ALBUM_DB_PGDATA)
    database = AlbumDatabase("musicbrainz")

    similars = []

    for a in with_track(albums, desc="search similar"):
        filter_params = [None, a.catalognumber, a.date, a.album, date_str_to_int(a.date), len(a.tracks), None, None]
        order_params = [a.catalognumber, a.album, extract_track_titles(a), None]
        # catalognumber 相等时 track count 可以不同
        tmp = database.select_albums(*[p if int(b) else None for p, b in zip(filter_params, "01000000")], *order_params)
        tmp += database.select_albums(*[p if int(b) else None for p, b in zip(filter_params, "00100100")], *order_params) or \
            database.select_albums(*[p if int(b) else None for p, b in zip(filter_params, "00001100")], *order_params)
        similars.append(tmp)

    # 匹配
    a2candidates = {a: cs for a, cs in zip(albums, similars)}
    matched = interactively_match_albums(a2candidates)

    # 合并
    for a1, j in matched.items():
        a2 = a2candidates[a1][j]
        for field in ["catalognumber", "date", "album"]:
            if not getattr(a1, field) and getattr(a2, field):
                setattr(a1, field, getattr(a2, field))
        if a2.tracks:
            a1.tracks = a2.tracks
        a1.links = a1.links + a2.links

    c_print(g_message.OP_20260331_075205.format(len(matched), len(albums)))


def _scrape_musicbrainz(urls: list[str], existing_albums: list[Album]) -> list[Album]:
    urls = [u for u in urls if u.startswith(MusicBrainzScraper.PAGE_ROOT_URL) or u.startswith(MusicBrainzScraper.PAGE_ROOT_URL)]
    if not urls:
        return []

    scraper = MusicBrainzScraper()

    # 获取 release ids
    r_ids = []
    for url in with_track(urls, desc=f"parse {scraper.NAME} url"):
        if "/artist/" in url:
            r_ids.extend(scraper.get_release_ids_from_artist(url.split("/artist/")[1].split("/")[0]))
        elif "/release/" in url:
            r_ids.append(url.split("/release/")[1].split("/")[0])
        elif "/release-group/" in url:
            r_ids.extend(scraper.get_release_ids_from_release_group(url.split("/release-group/")[1].split("/")[0]))
        elif "/series/" in url:
            r_ids.extend(scraper.get_release_ids_from_series(url.split("/series/")[1].split("/")[0]))

    # 过滤 已存在 的 album ids
    existing_r_ids = [link.split("/")[-1] for a in existing_albums for link in a.links if link.startswith(MusicBrainzScraper.PAGE_ROOT_URL)]
    r_ids = list(set(r_ids) - set(existing_r_ids))

    if not r_ids:
        return []

    # 开始 获取 元数据
    database = None
    if is_postgres_running(g_settings.ALBUM_DB_PGDATA) and MusicBrainzScraper.NAME in AlbumDatabase.list_album_databases():
        database = AlbumDatabase(MusicBrainzScraper.NAME)

    new_albums = []
    for r_id in with_track(r_ids, desc=f"scrape {scraper.NAME}"):
        if database:
            albums = database.select_albums(filter_source_id=r_id) or scraper.get_album_from_release(r_id)
        else:
            albums = scraper.get_album_from_release(r_id)
        new_albums.extend(albums)

    return new_albums


def _scrape_dojinmusicinfo(urls: list[str], existing_albums: list[Album]) -> list[Album]:
    urls = [u for u in urls if u.startswith(DojinMusicInfoScraper.ROOT_URL)]
    if not urls:
        return []

    scraper = DojinMusicInfoScraper()

    # 获取 cd ids
    cd_ids = []
    for url in with_track(urls, desc=f"parse {scraper.NAME} url"):
        if "/cd/" in url:
            cd_ids.append(url.split("/cd/")[1].split("/")[0])
        elif "/circle/" in url:
            circle_id = url.split("/")[-1]
            cd_ids.extend(scraper.get_cd_ids_from_circle(circle_id))
        elif "/artist/" in url:
            artist_id = url.split("/")[-1]
            cd_ids.extend(scraper.get_cd_ids_from_artist(artist_id))

    # 过滤 已存在 的 cd ids
    existing_cd_ids = [link.split("/")[-1] for a in existing_albums for link in a.links if link.startswith(DojinMusicInfoScraper.ROOT_URL)]
    cd_ids = list(set(cd_ids) - set(existing_cd_ids))

    if not cd_ids:
        return []

    # 开始 获取 元数据
    database = None
    if is_postgres_running(g_settings.ALBUM_DB_PGDATA) and DojinMusicInfoScraper.NAME in AlbumDatabase.list_album_databases():
        database = AlbumDatabase(DojinMusicInfoScraper.NAME)

    new_albums = []
    for cd_id in with_track(cd_ids, desc=f"scrape {scraper.NAME}"):
        if database:
            albums = database.select_albums(filter_source_id=cd_id) or [scraper.get_album_from_cd(cd_id)]
        else:
            albums = [scraper.get_album_from_cd(cd_id)]
        new_albums.extend(albums)

    return new_albums


def _scrape_lastfm(urls: list[str], existing_albums: list[Album]) -> list[Album]:
    urls = [u for u in urls if u.startswith(LastFMScraper.PAGE_ROOT_URL)]
    if not urls:
        return []

    scraper = LastFMScraper(g_settings.lastfm_api_key)

    # 获取 album ids
    a_ids = []
    for url in with_track(urls, desc=f"parse {scraper.NAME} url"):
        artist, album = (url.removeprefix(LastFMScraper.PAGE_ROOT_URL).strip("/").split("/") + [""])[:2]
        artist, album = artist.strip(), album.strip()
        if album:
            a_ids.append((artist, album))
        else:
            a_ids.extend((artist, n) for n in scraper.get_album_names_from_artist(artist))

    # 过滤 已存在 的 cd ids
    existing_a_ids = [tuple(link.split("/")[-2:]) for a in existing_albums for link in a.links if link.startswith(LastFMScraper.PAGE_ROOT_URL)]
    a_ids = list(set(a_ids) - set(existing_a_ids))

    if not a_ids:
        return []

    # 开始 获取 元数据
    new_albums = []
    for a_id in with_track(a_ids, desc=f"scrape {scraper.NAME}"):
        new_albums.append(scraper.get_album(*a_id))

    return new_albums


def _scrape_neteasecloudmusic(urls: list[str], existing_albums: list[Album]) -> list[Album]:
    urls = [u for u in urls if u.startswith(NeteaseCloudMusicScraper.PAGE_ROOT_URL)]
    if not urls:
        return []

    scraper = NeteaseCloudMusicScraper()

    # 获取 album ids
    a_ids = []
    for url in with_track(urls, desc=f"parse {scraper.NAME} url"):
        if "/#/album" in url:
            a_ids.append(url.split("?id=")[1].split("/")[0])
        elif "/#/artist" in url:
            artist_id = url.split("?id=")[1].split("/")[0]
            a_ids.extend(scraper.get_album_ids_from_artist(artist_id))

    # 过滤 已存在 的 album ids
    existing_a_ids = [link.split("?id=")[1] for a in existing_albums for link in a.links if link.startswith(NeteaseCloudMusicScraper.PAGE_ROOT_URL)]
    a_ids = list(set(a_ids) - set(existing_a_ids))

    if not a_ids:
        return []

    # 开始 获取 元数据
    new_albums = []
    for a_id in with_track(a_ids, desc=f"scrape {scraper.NAME}"):
        new_albums.append(scraper.get_album_from_album(a_id))

    return new_albums


def _scrape_applemusic(urls: list[str], existing_albums: list[Album]) -> list[Album]:
    urls = [u for u in urls if u.startswith(AppleMusicScraper.PAGE_ROOT_URL)]
    if not urls:
        return []

    scraper = AppleMusicScraper()
    scraper.init_api_key()

    # 获取 album ids
    a_ids = []
    for url in with_track(urls, desc=f"parse {scraper.NAME} url"):
        storefront, x = url.removeprefix(AppleMusicScraper.PAGE_ROOT_URL).strip("/").split("/")[:2]
        if x == "album":
            a_ids.append(url.strip("/").split("/")[-1])
        elif x == "artist":
            artist_id = url.strip("/").split("/")[-1]
            a_ids.extend(scraper.get_album_ids_from_artist(storefront, artist_id))

    # 过滤 已存在 的 album ids
    existing_a_ids = [link.split("/")[-1] for a in existing_albums for link in a.links if link.startswith(AppleMusicScraper.PAGE_ROOT_URL)]
    a_ids = list(set(a_ids) - set(existing_a_ids))

    if not a_ids:
        return []

    # 开始 获取 元数据
    new_albums = []
    for batch in itertools.batched(with_track(a_ids, desc=f"scrape {scraper.NAME}"), n=10):
        new_albums.extend(scraper.get_albums(storefront, batch).values())

    return new_albums


def _scrape_qqmusic(urls: list[str], existing_albums: list[Album]) -> list[Album]:
    urls = [u for u in urls if u.startswith(QQMusicScraper.PAGE_ROOT_URL)]
    if not urls:
        return []

    scraper = QQMusicScraper()

    # 获取 album ids
    a_ids = []
    for url in with_track(urls, desc=f"parse {scraper.NAME} url"):
        if "/albumDetail/" in url:
            a_ids.append(url.split("/albumDetail/")[1].split("/")[0])
        elif "/singer/" in url:
            singer_id = url.split("/")[-1]
            a_ids.extend(scraper.get_album_ids_from_singer(singer_id))

    # 过滤 已存在 的 album ids
    existing_a_ids = [link.split("/")[-1] for a in existing_albums for link in a.links if link.startswith(QQMusicScraper.PAGE_ROOT_URL)]
    a_ids = list(set(a_ids) - set(existing_a_ids))

    if not a_ids:
        return []

    # 开始 获取 元数据
    new_albums = []
    for a_id in with_track(a_ids, desc=f"scrape {scraper.NAME}"):
        new_albums.append(scraper.get_album_from_album(a_id))

    return new_albums


def _scrape_vocadb(urls: list[str], existing_albums: list[Album]) -> list[Album]:
    urls = [u for u in urls if u.startswith(VocaDBScraper.PAGE_ROOT_URL)]
    if not urls:
        return []

    scraper = VocaDBScraper()

    # 获取 album ids
    a_ids = []
    for url in with_track(urls, desc=f"parse {scraper.NAME} url"):
        if "/Al/" in url:
            a_ids.append(url.split("/Al/")[1].split("/")[0])
        elif "/Ar/" in url:
            artist_id = url.split("/Ar/")[1].split("/")[0]
            a_ids.extend(scraper.get_album_ids_from_artist(artist_id))

    # 过滤 已存在 的 album ids
    existing_a_ids = [link.split("/")[-1] for a in existing_albums for link in a.links if link.startswith(VocaDBScraper.PAGE_ROOT_URL)]
    a_ids = list(set(a_ids) - set(existing_a_ids))

    if not a_ids:
        return []

    # 开始 获取 元数据
    new_albums = []
    for a_id in with_track(a_ids, desc=f"scrape {scraper.NAME}"):
        new_albums.extend(scraper.get_albums_from_album(a_id))

    return new_albums


def scrape_metadata():
    input_urls = c_ask(g_message.OP_20260307_103501, return_type=str, markup=True)
    input_path = c_ask(g_message.OP_20260307_103502, default=Path(g_settings.TMP_DIRECTORY), return_type=Path)

    if input_path.is_file():
        metadata_file = input_path
    else:
        input_path.mkdir(parents=True, exist_ok=True)
        metadata_file = input_path / f"scrape-{datetime.now().strftime("%Y%m%d-%H%M%S")}.toml"

    urls = list(map(str.strip, input_urls.split()))
    existing_albums = load_albums_from_toml(metadata_file) if metadata_file.exists() else []

    # 启动 PostgreSQL
    pgdata = Path(g_settings.ALBUM_DB_PGDATA)
    is_pgdata_inited(pgdata) and not is_postgres_running(pgdata) and pg_ctl_start(pgdata)

    # 抓取元数据
    scrape_funcs = [_scrape_vgmdb, _scrape_musicbrainz, _scrape_dojinmusicinfo, 
                    _scrape_lastfm, _scrape_qqmusic, _scrape_neteasecloudmusic, 
                    _scrape_applemusic, _scrape_vocadb]
    new_albums = list(itertools.chain.from_iterable(func(urls, existing_albums) for func in scrape_funcs))
    c_print(g_message.OP_20260307_103504.format(len(new_albums)))

    # 补全 vgmdb 来源的专辑
    from_vgmdbs = [a for a in new_albums if a.links[0].startswith(VGMdbScraper.ROOT_URL)]
    if from_vgmdbs and c_ask(g_message.OP_20260307_103506.format(len(from_vgmdbs)), choices=["Y", "N"], default="Y"):
        _patch_vgmdb_albums(from_vgmdbs)

    dump_albums_to_toml(existing_albums + new_albums, metadata_file)
    c_print(g_message.OP_20260307_103505.format(len(new_albums), metadata_file))


if __name__ == "__main__":
    scrape_metadata()

