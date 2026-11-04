import time
from typing import Optional

from src.core.basemodels import Album, Track
from src.core.logger import logger
from src.scrapers._scraper import _Scraper


class KuGouMusicScraper(_Scraper):

    NAME = "kugoumusic"
    _REQUEST_INTERVAL = 0.25
    _REQUEST_HEADERS = {
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
        "referer": "https://www.kugou.com/"
    }

    PAGE_ROOT_URL = "https://www.kugou.com"
    ALBUM_PAGE_URL = f"{PAGE_ROOT_URL}/album/info/{{}}/"

    def get_album_ids_from_singer(self, singer_mid: str) -> set[str]:
        """
        给定 singermid 获取 albummid 集合。
        """
        pass

    def get_album_from_album(self, album_id: str) -> Album:
        """
        给定 album id 获取 Album 模型。
        """
        return self.get_album_from_album_v2(album_id)[0]

    def get_album_by_encode_song_id_v2(self, encode_song_id: str) -> tuple[Album, list[str], list[str]]:
        """
        给定 encode_song_id 获取 (Album 模型, song_hashs, best_qualities) 。
        """
        logger.info(f"Will get album. {encode_song_id}")

        url = f"https://wwwapi.kugou.com/play/songinfo?srcappid=2919&clientver=20000&clienttime=1793715315919&mid=b1e0e0bf9de98aac69de5bdfbb23b47d&uuid=b1e0e0bf9de98aac69de5bdfbb23b47d&dfid=3f0MBR3wXvFq4ahYFL28eptA&appid=1014&platid=4&encode_album_audio_id=h9sbwb8&token=3e4bb99f6018cceb1c224ece8dc18d6341720f7aef0f4df9e0d572d60d64fe4b&userid=2190339007&signature=50247bb5b4e62cea467d051667ff5fbb"

        song_hashs = self._get_song_hashs_by_album_id(album_id)
        album, best_qualities = self._get_album_by_song_hashs(song_hashs)

        album.links = ("",)

        logger.debug(f"{album, song_hashs, best_qualities}")
        return album, song_hashs, best_qualities

    def _get_song_hashs_by_album_id(self, album_id: str) -> list[str]:
        """
        给定 album id 获取 song_hashs。
        """
        # 接口来源
        # https://github.com/lyswhut/lx-music-desktop/blob/master/src/renderer/utils/musicSdk/kg/album.js

        logger.info(f"Will get song hashs from album id. {album_id}")

        song_hashs = []
        limit = 200
        page = 1
        while True:
            url = f"http://mobiles.kugou.com/api/v3/album/song?version=9108&albumid={album_id}&plat=0&pagesize={limit}&area_code=0&page={page}&with_res_tag=0"
            resp = self._scraper_get(url).json()

            song_hashs.extend(s["hash"] for s in resp["data"]["info"])

            total = resp["data"]["total"]
            logger.info(f"limit: {limit}, page: {page}, got {total} songs. {url}")
            if total <= limit:
                logger.info(f"Reached the last page.")
                break

            page += 1

        logger.info(f"Got {len(song_hashs)} song hashs. {song_hashs}")
        return song_hashs

    def _get_album_by_song_hashs(self, song_hashs: list[str]) -> tuple[Album, list[str]]:
        """
        给定同一专辑的所有 song_hashs 获取 (Album 模型, best_qualities) 。
        """
        # 接口来源
        # https://github.com/lyswhut/lx-music-desktop/blob/master/src/renderer/utils/musicSdk/kg/musicInfo.js
        if not song_hashs:
            raise ValueError(f"song hashs empty.")

        logger.info(f"Will get songs. {song_hashs}")

        album: Optional[Album] = None
        tracks, best_qualities = [], []

        url = "http://gateway.kugou.com/v3/album_audio/audio"
        headers = {
            "KG-THash": "13a3164",
            "KG-RC": "1",
            "KG-Fake": "0",
            "KG-RF": "00869891",
            "User-Agent": "Android712-AndroidPhone-11451-376-0-FeeCacheUpdate-wifi",
            "x-router": "kmr.service.kugou.com",
        }

        for i in range(0, len(song_hashs), 100):
            chunk = song_hashs[i:i + 100]
            body = {
                "area_code": "1",
                "show_privilege": 1,
                "show_album_info": "1",
                "is_publish": "",
                "appid": 1005,
                "clientver": 11451,
                "mid": "1",
                "dfid": "-",
                "clienttime": int(time.time() * 1000),
                "key": "OIlwieks28dk2k092lksi2UIkp",
                "fields": "album_info,author_name,audio_info,ori_audio_name,base,songname,classification",
                "data": [{"hash": h} for h in chunk],
            }
            resp = self._scraper_post(url, json=body, headers=headers, timeout=15).json()

            for d in resp["data"]:
                if album is None:
                    album = Album(date=d[0]["album_info"]["publish_date"], album=d[0]["album_info"]["album_name"])
                tracks.append(Track(title=d[0]["ori_audio_name"], artist=d[0]["author_name"]))
                if d[0]["audio_info"]["filesize_flac"]:
                    best_qualities.append("flac")
                elif d[0]["audio_info"]["filesize_320"]:
                    best_qualities.append("320k")
                elif d[0]["audio_info"]["filesize_128"]:
                    best_qualities.append("128k")
                else:
                    best_qualities.append("")

        for i, t in enumerate(tracks):
            t.tracknumber = i + 1

        album.tracks = tracks
        return album, best_qualities




