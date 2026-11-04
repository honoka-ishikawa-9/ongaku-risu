from src.core.basemodels import Album, Track
from src.core.logger import logger
from src.scrapers._scraper import _Scraper


class QQMusicScraper(_Scraper):

    NAME = "qqmusic"
    _REQUEST_INTERVAL = 0.25
    _REQUEST_HEADERS = {
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
        "referer": "https://y.qq.com/"
    }

    PAGE_ROOT_URL = "https://y.qq.com/n/ryqq_v2"
    ALBUM_PAGE_URL = f"{PAGE_ROOT_URL}/albumDetail/{{}}"

    def get_album_ids_by_singer_mid(self, singer_mid: str) -> set[str]:
        """
        给定 singermid 获取 albummid 集合。
        """
        # 接口来源
        # https://github.com/lyswhut/lx-music-desktop/tree/master/src/renderer/utils/musicSdk/tx/singer.js

        logger.info(f"Will get singer. {singer_mid}")

        limit = 50
        url = "https://u.y.qq.com/cgi-bin/musicu.fcg"
        payload = {
            "comm": {
                "cv": 4747474,
                "ct": 24,
                "format": "json",
                "inCharset": "utf-8",
                "outCharset": "utf-8",
                "uin": 0,
            },
            "req": {
                "module": "music.musichallAlbum.AlbumListServer",
                "method": "GetAlbumList",
                "param": {
                    "singerMid": singer_mid,
                    "order": 0,
                    "begin": None,
                    "num": limit,
                    "songNumTag": 0,
                    "singerID": 0,
                },
            },
        }

        album_ids = set()
        page = 0
        while True:
            payload["req"]["param"]["begin"] = page * limit
            resp = self._scraper_post(url, json=payload).json()
            a_ids = [a["albumMid"] for a in resp["req"]["data"]["albumList"]]
            album_ids.update(a_ids)
            logger.info(f"Page {page} has {len(a_ids)} album ids.")
            if len(album_ids) >= resp["req"]["data"]["total"]:
                logger.info(f"Reached the last page. {page}")
                break
            page += 1

        logger.info(f"Got {len(album_ids)} album ids from singer {singer_mid}.")
        logger.debug(album_ids)
        return album_ids

    def get_album_by_album_mid(self, album_mid: str) -> Album:
        """
        给定 albummid 获取 Album 模型。
        """
        return self.get_album_by_album_mid_v2(album_mid)[0]

    def get_album_by_album_mid_v2(self, album_mid: str) -> tuple[Album, list[str], list[str]]:
        """
        给定 albummid 获取 (Album 模型, song_mids, best_qualities) 。
        """
        # 接口来源
        # https://y.qq.com/n/ryqq_v2/albumDetail/001DPOMY1JWLSL

        url = f"https://c6.y.qq.com/v8/fcg-bin/musicmall.fcg?cv=4747474&ct=24&format=json&inCharset=utf-8&outCharset=utf-8&notice=0&platform=yqq.json&needNewCode=1&uin=1152921505363518835&g_tk_new_20200303=2000045197&g_tk=2000045197&cmd=get_album_buy_page&albummid={album_mid}&albumid=0"
        logger.info(f"Will get album. {url}")

        resp = self._scraper_get(url).json()

        song_mids = [s["songmid"] for s in resp["data"]["songlist"]]

        best_qualities = []
        for s in resp["data"]["songlist"]:
            if s["sizeflac"]:
                best_qualities.append("flac")
            elif s["size320"]:
                best_qualities.append("320k")
            elif s["size128"]:
                best_qualities.append("128k")
            else:
                best_qualities.append("")

        tracks = tuple(Track(tracknumber=s["belongCD"], title=s["songname"], artist="/".join(a["name"] for a in s["singer"])) 
                       for s in resp["data"]["songlist"])
        album = Album(date=resp["data"]["publictime"], album=resp["data"]["album_name"], 
                      tracks=tracks, links=(self.ALBUM_PAGE_URL.format(album_mid),))

        logger.info(f"Got album info from album id {album_mid}. {album.album}")
        logger.debug(f"{album}")
        logger.debug(f"{song_mids}")
        logger.debug(f"{best_qualities}")
        return album, song_mids, best_qualities



