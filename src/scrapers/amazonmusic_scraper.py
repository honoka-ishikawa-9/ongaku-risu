import uncurl

from src.core.basemodels import Album, Track
from src.core.logger import logger
from src.scrapers._scraper import _Scraper


class AmzazonMusicScraper(_Scraper):

    NAME = "amazonmusic"

    PAGE_ROOT_URL = "https://music.amazon.com"
    ALBUM_PAGE_URL = f"{PAGE_ROOT_URL}/album/{{}}"

    def __init__(self, curl_command: str) -> None:
        """
        :param curl_command: single line curl (bash) command
        """
        super().__init__()
        context = uncurl.parse_context(curl_command)
        self.headers, self.cookies = context.headers, context.cookies
        self.headers.pop("cookie", None)

    def get_album_ids_by_artist_id(self, artist_id: str) -> set[str]:
        logger.info(f"Will get artist. {artist_id}")

        url = "https://gql.music.amazon.com"
        payload = {
            "operationName": "ChronologicalAlbumsPage",
            "variables": {
                "id": artist_id,
                "firstLimit": 20,
                "isAuthenticated": True
            },
            "extensions": {
                "clientLibrary": {
                    "name": "@apollo/client",
                    "version": "4.1.6"
                },
                "persistedQuery": {
                    "version": 1,
                    "sha256Hash": "26f23c45bb46416020a952b5c3ab15c4dd81ea1ac8d469d4cb1244223ee99e27"
                }
            }
        }

        album_ids = set()
        page = 1

        while True:
            resp = self._scraper_post(url, json=payload, headers=self.headers, cookies=self.cookies).json()
            a_ids = [a["node"]["id"] for a in resp["data"]["artist"]["releases"]["edges"]]
            album_ids.update(a_ids)
            logger.info(f"page {page} has {len(a_ids)} album ids.")
            if not resp["data"]["artist"]["releases"]["pageInfo"]["hasNextPage"]:
                logger.info(f"Reached the last page. {page}")
                break

            page += 1
            payload["variables"]["afterCursor"] = resp["data"]["artist"]["releases"]["pageInfo"]["token"]

        logger.info(f"Artist has {len(album_ids)} albums. {artist_id}")
        logger.debug(album_ids)
        return album_ids

    def get_album_by_album_id(self, album_id: str) -> Album:
        logger.info(f"Will get album. {album_id}")

        url = "https://gql.music.amazon.com"
        payload = {
            "operationName": "AlbumDetailPage",
            "variables": {
                "id": album_id,
                "isAuthenticated": True,
                "includeMerch": True,
                "includeAlbumAbout": False,
                "includePurchaseOptions": False,
                "includePreorderMessage": False
            },
            "extensions": {
                "clientLibrary": {
                    "name": "@apollo/client",
                    "version": "4.1.6"
                },
                "persistedQuery": {
                    "version": 1,
                    "sha256Hash": "d1f0e29ebf0bb8631650eaffa47a4ec6f2c26a0114e5a0c2bcc00915998201bf"
                }
            }
        }

        resp = self._scraper_post(url, json=payload, headers=self.headers, cookies=self.cookies).json()

        tracks = [Track(tracknumber=t["node"]["trackNumber"], title=t["node"]["title"], artist=",".join(a["node"]["name"] for a in t["node"]["contributingArtists"]["edges"])) 
                  for t in resp["data"]["album"]["tracksConnection"]["edges"]]
        album = Album(date=resp["data"]["album"]["releaseDate"].split("T")[0], 
                      album=resp["data"]["album"]["title"], tracks=tracks, 
                      links=(self.ALBUM_PAGE_URL.format(album_id),))
        logger.debug(album)
        return album



