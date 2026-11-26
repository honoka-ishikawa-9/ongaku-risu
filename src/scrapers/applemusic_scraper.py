import re

import requests
from lxml import etree

from src.core.basemodels import Album, Track
from src.core.logger import logger
from src.scrapers._scraper import _Scraper


class AppleMusicScraper(_Scraper):

    NAME = "applemusic"

    _REQUEST_INTERVAL = 0.25

    ROOT_URL = "https://api.music.apple.com"
    PAGE_ROOT_URL = "https://music.apple.com"

    def __init__(self, developer_token: str = "") -> None:
        super().__init__()
        self.headers = {
            "Authorization": f"Bearer {developer_token}",
            "Origin": self.PAGE_ROOT_URL,
            "Referer": self.PAGE_ROOT_URL,
            "User-Agent": "Mozilla/5.0"
        }

    @staticmethod
    def get_free_developer_token() -> str:
        # 接口来源
        # https://github.com/fabi321/mbmc/blob/main/src/mbmc/providers/apple_music.py
        resp = requests.get(f"{AppleMusicScraper.PAGE_ROOT_URL}/us/search?term=beatles")
        html: etree._Element = etree.HTML(resp.text)
        script_src = html.xpath("//script[@type='module' and @crossorigin]/@src")[0]
        script_url = AppleMusicScraper.PAGE_ROOT_URL + script_src
        script_content = requests.get(script_url).text
        developer_token = re.search(r'const\s+[a-zA-Z]+\s*=\s*"(ey.+?)"', script_content).group(1)
        logger.info(f"Got developer token. {developer_token}")
        return developer_token

    def get_album_ids_by_artist_id(self, storefront: str, artist_id: str) -> set[str]:
        """
        给定 storefront 和 artist id 获取 album id 集合。
        """
        logger.info(f"Will get artist. {artist_id}")

        next_url = f"{self.ROOT_URL}/v1/catalog/{storefront}/artists/{artist_id}/albums"
        album_ids = set()

        while True:
            resp = self._scraper_get(next_url, headers=self.headers).json()
            a_ids = [d["id"] for d in resp["data"]]
            album_ids.update(a_ids)
            logger.info(next_url)
            logger.info(f"url has {len(a_ids)} album ids.")
            next_url = f"{self.ROOT_URL}/{resp['next']}" if "next" in resp else None
            if not next_url:
                logger.info("Reached the last page.")
                break

        logger.info(f"Got {len(album_ids)} album ids from artist. {storefront} {artist_id}")
        logger.debug(album_ids)
        return album_ids

    def get_albums_by_album_ids(self, storefront: str, album_ids: list[str]) -> dict[str, Album]:
        """
        给定 storefront 和 album id 列表 获取 Album 模型字典。
        """
        url = f"{self.ROOT_URL}/v1/catalog/{storefront}/albums?ids={','.join(album_ids)}"
        logger.info(f"Will get albums. {album_ids}")
        logger.info(url)

        resp = self._scraper_get(url, headers=self.headers).json()

        albums = {}
        for datum in resp["data"]:
            tracks = [Track(tracknumber=t["attributes"]["trackNumber"], title=t["attributes"]["name"], artist=t["attributes"]["artistName"]) 
                    for t in datum["relationships"]["tracks"]["data"]]
            album = Album(date=datum["attributes"]["releaseDate"], album=datum["attributes"]["name"], 
                          tracks=tracks, links=[datum["attributes"]["url"]])
            albums[datum["id"]] = album
        
        logger.info(f"Got {len(albums)} albums from {len(album_ids)} album ids. {album_ids}")
        logger.debug(albums)
        return albums



