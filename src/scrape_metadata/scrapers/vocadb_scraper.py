import itertools

from src.core.basemodels import Album, Track, Disc
from src.core.logger import logger
from src.scrape_metadata.scrapers._common import split_multi_disc_album
from src.scrape_metadata.scrapers._scraper import _Scraper


class VocaDBScraper(_Scraper):

    NAME = "vocadb"

    ROOT_URL = "https://vocadb.net/api"
    PAGE_ROOT_URL = "https://vocadb.net"
    ALBUM_PAGE_URL = f"{PAGE_ROOT_URL}/Al/{{}}"

    def get_album_ids_from_artist(self, artist_id: str) -> set[str]:
        """
        给定 artist id 获取 album id 集合。
        """
        logger.info(f"Will get artist. {artist_id}")

        limit = 100
        album_ids = set()

        while True:
            url = (f"{self.ROOT_URL}/albums"
                   f"?start={len(album_ids)}&getTotalCount=true&maxResults={limit}&fields=None"
                   f"&lang=Default&nameMatchMode=Auto&discTypes=Unknown&artistId%5B%5D={artist_id}"
                   f"&artistParticipationStatus=OnlyMainAlbums&childVoicebanks=false&deleted=false")
            resp = self._scraper_get(url).json()
            a_ids = [a["id"] for a in resp["items"]]
            album_ids.update(a_ids)
            logger.info(f"limit: {limit}, offset: {len(album_ids)}, got {len(a_ids)} album ids.")
            if len(album_ids) >= resp["totalCount"]:
                logger.info(f"Reached the last page.")
                break

        logger.info(f"Got {len(album_ids)} album ids.")
        return album_ids

    def get_albums_from_album(self, album_id: str) -> list[Album]:
        """
        给定 album id 获取 Album 模型列表。
        """
        url = f"https://vocadb.net/api/albums/{album_id}/details"
        logger.info(f"Will get album. {url}")

        resp = self._scraper_get(url).json()

        discs = []
        keyfunc = lambda x:x["discNumber"]
        for k, g in itertools.groupby(sorted(resp["songs"], key=keyfunc), key=keyfunc):
            tracks = [Track(tracknumber=s["trackNumber"], title=s["name"], artist=s.get("song", {}).get("artistString", "")) 
                      for s in g]
            discs.append(Disc(discnumber=k, tracks=tracks))

        resp_date = resp["originalRelease"].get("releaseDate")
        if resp_date and not resp_date["isEmpty"]:
            date = "{:04d}-{:02d}-{:02d}".format(resp_date["year"], resp_date["month"], resp_date["day"])
        else:
            date = ""

        catnos = list(filter(None, map(str.strip, resp["originalRelease"].get("catNum", "").split("/"))))

        return split_multi_disc_album(catnos, date, resp["name"], discs=discs, 
                                      link=self.ALBUM_PAGE_URL.format(album_id))







