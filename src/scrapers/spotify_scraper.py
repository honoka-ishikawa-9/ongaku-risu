import requests

from src.core.basemodels import Album, Track
from src.core.logger import logger
from src.scrapers._scraper import _Scraper


class SpotifyScraper(_Scraper):

    NAME = "spotify"

    ROOT_URL = "https://api.spotify.com/v1"
    PAGE_ROOT_URL = "https://open.spotify.com"

    def __init__(self, access_token: str) -> None:
        super().__init__()
        self.headers = {"Authorization": f"Bearer {access_token}"}

    @staticmethod
    def get_free_access_token() -> str:
        # https://github.com/mauricegift/free-spotify-token
        res = requests.get('https://stoken.gifted.co.ke/token.json').json()
        token = res['token']
        logger.info(f"Got access token. {token}")
        return token

    def get_album_ids_by_artist_id(self, artist_id: str) -> set[str]:
        logger.info(f"Will get artist. {artist_id}")

        album_ids = set()
        page = 0

        while True:
            url = f"{self.ROOT_URL}/artists/{artist_id}/albums?include_groups=album,single&limit=10&page={page}"
            resp = self._scraper_get(url, headers=self.headers).json()
            a_ids = [a["id"] for a in resp["items"]]
            album_ids.update(a_ids)
            logger.info(url)
            logger.info(f"page {page} has {len(a_ids)} album ids.")
            if len(album_ids) >= resp["total"]:
                logger.info(f"Reached the last page. {page}")
                break

            page += 1

        logger.info(f"Artist has {len(album_ids)} albums. {artist_id}")
        logger.debug(album_ids)
        return album_ids

    def get_album_by_album_id(self, album_id: str) -> Album:
        logger.info(f"Will get album. {album_id}")

        url = f"{self.ROOT_URL}/albums/{album_id}"
        logger.info(url)

        resp = self._scraper_get(url, headers=self.headers).json()

        tracks = [Track(tracknumber=t["track_number"], title=t["name"], artist=",".join(a["name"] for a in t["artists"])) 
                  for t in resp["tracks"]["items"]]
        album = Album(date=resp["release_date"], album=resp["name"], tracks=tracks, links=(resp["external_urls"]["spotify"],))
        logger.debug(album)
        return album






