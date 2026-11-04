import datetime

from src.core.basemodels import Album, Track
from src.core.logger import logger
from src.scrapers._scraper import _Scraper


class NeteaseCloudMusicScraper(_Scraper):

    NAME = "neteasecloudmusic"
    _REQUEST_INTERVAL = 0.25
    _REQUEST_HEADERS = {
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36",
        "referer": "https://music.163.com"
    }

    PAGE_ROOT_URL = "https://music.163.com/#"
    ALBUM_PAGE_URL = f"{PAGE_ROOT_URL}/album?id={{}}"

    def get_album_ids_by_artist_id(self, artist_id: str) -> set[str]:
        """
        给定 artist id 获取 album id 集合。
        """
        # 接口来源
        # https://github.com/NeteaseCloudMusicApiEnhanced/api-enhanced/blob/main/module/artist_album.js
  
        logger.info(f"Will get artist. {artist_id}")

        limit = 50
        album_ids = set()

        while True:
            url = f"https://music.163.com/api/artist/albums/{artist_id}?limit={limit}&offset={len(album_ids)}&total=true"
            resp = self._scraper_get(url).json()
            a_ids = [a["id"] for a in resp["hotAlbums"]]
            album_ids.update(a_ids)
            logger.info(url)
            logger.info(f"limit: {limit}, offset: {len(album_ids)}, has {len(a_ids)} album ids.")
            if len(album_ids) >= resp["artist"]["albumSize"]:
                logger.info(f"Reached the last page.")
                break

        logger.info(f"Got {len(album_ids)} album ids from artist {artist_id}.")
        logger.debug(album_ids)
        return album_ids

    def get_album_by_album_id(self, album_id: str) -> Album:
        """
        给定 album id 获取 Album 模型。
        """
        return self.get_album_by_album_id_v2(album_id)[0]

    def get_album_by_album_id_v2(self, album_id: str) -> tuple[Album, list[str], list[str]]:
        """
        给定 album id 获取 (Album 模型, song_ids, best_qualities) 。
        """
        # 接口来源
        # https://github.com/NeteaseCloudMusicApiEnhanced/api-enhanced/blob/main/module/album.js

        url = f"https://music.163.com/api/v1/album/{album_id}"
        logger.info(f"Will get album. {url}")

        resp = self._scraper_get(url).json()

        song_ids = [s["id"] for s in resp["songs"]]

        best_qualities = []
        for s in resp["songs"]:
            if s["sq"] and s["sq"].get("size"):
                best_qualities.append("flac")
            elif s["h"] and s["h"].get("size"):
                best_qualities.append("320k")
            elif s["l"] and s["l"].get("size"):
                best_qualities.append("128k")
            else:
                best_qualities.append("")
    
        tracks = tuple(Track(tracknumber=s["no"], title=s["name"], artist="/".join(a["name"] for a in s["ar"])) 
                       for s in resp["songs"])
        date = datetime.datetime.fromtimestamp(resp["album"]["publishTime"] / 1000).strftime("%Y-%m-%d")
        album = Album(date=date, album=resp["album"]["name"], 
                      tracks=tracks, links=(self.ALBUM_PAGE_URL.format(album_id),))

        logger.info(f"Got album info from album id {album_id}. {album.album}")
        logger.debug(f"{album}")
        logger.debug(f"{song_ids}")
        logger.debug(f"{best_qualities}")
        return album, song_ids, best_qualities





