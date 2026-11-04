
from src.core.basemodels import Album, Track
from src.core.logger import logger
from src.scrapers._scraper import _Scraper


class LastFMScraper(_Scraper):

    NAME = "lastfm"

    ROOT_URL = "https://ws.audioscrobbler.com/2.0"
    PAGE_ROOT_URL = "https://www.last.fm/music"

    def __init__(self, api_key: str) -> None:
        super().__init__()
        self.api_key = api_key

    def get_album_names_by_artist_name(self, artist_name: str) -> set[str]:
        """
        给定 artist name 获取 album name 集合。
        """
        logger.info(f"Will get artist. {artist_name}")

        album_names = set()
        page = 1

        while True:
            url = f"{self.ROOT_URL}/?method=artist.gettopalbums&api_key={self.api_key}&artist={artist_name}&page={page}&format=json"
            resp = self._scraper_get(url).json()
            a_names = [self._quote(a["url"].split("/")[-1]) for a in resp["topalbums"]["album"]]
            album_names.update(a_names)
            logger.info(url)
            logger.info(f"page {page} has {len(a_names)} album names.")
            if page >= int(resp["topalbums"]["@attr"]["totalPages"]):
                logger.info(f"Reached the last page. {page}")
                break

            page += 1

        logger.info(f"Artist has {len(album_names)} albums. {artist_name}")
        logger.debug(album_names)
        return album_names

    def get_album_by_name(self, artist_name: str, album_name: str) -> Album:
        """
        给定 artist name 和 album name 获取 Album 。
        """
        logger.info(f"Will get album. {artist_name, album_name}")

        artist_name, album_name = self._quote(artist_name), self._quote(album_name)
        url = f"{self.ROOT_URL}/?method=album.getinfo&api_key={self.api_key}&artist={artist_name}&album={album_name}&format=json"
        logger.info(url)

        resp = self._scraper_get(url).json()
        track_data = resp["album"].get("tracks", {}).get("track", [])
        track_data = [track_data] if isinstance(track_data, dict) else track_data
        tracks = [Track(tracknumber=t["@attr"]["rank"], title=t["name"], artist=t["artist"]["name"]) 
                  for t in track_data]
        album = Album(album=resp["album"]["name"], tracks=tracks, links=[resp["album"]["url"]])
        logger.debug(album)
        return album

    @staticmethod
    def _quote(s: str) -> str:
        """
        """
        # Last.FM album 页面 url -> api url 特殊字符处理 
        _map = {"&": "%26", "%252B": "%2B"}
        for k, v in _map.items():
            s = s.replace(k, v)
        return s




