import itertools

from src.core.basemodels import Album, Disc, Track
from src.core.logger import logger
from src.scrapers._common import split_multi_disc_album
from src.scrapers._scraper import _Scraper


class MusicBrainzScraper(_Scraper):

    NAME = "musicbrainz"
    _REQUEST_HEADERS = {
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36"
    }

    ROOT_URL = "https://musicbrainz.org/ws/2"
    PAGE_ROOT_URL = "https://musicbrainz.org"
    RELEASE_PAGE_URL = f"{PAGE_ROOT_URL}/release/{{}}"

    def get_release_ids_by_artist_id(self, artist_id: str) -> set[str]:
        """
        给定 artist mbid 获取 release mbid 集合。
        """
        r_ids = set()
        resp = self.lookup_entity(artist_id, "artist", "releases+release-groups")
        r_ids.update([r["id"] for r in resp["releases"]])
        [r_ids.update(self.get_release_ids_by_release_group_id(rg["id"])) for rg in resp["release-groups"]]
        logger.info(f"Artist has {len(r_ids)} releases. {artist_id}")
        logger.debug(r_ids)
        return r_ids

    def get_release_ids_by_series_id(self, series_id: str) -> set[str]:
        """
        给定 series mbid 获取 release mbid 集合。
        """
        r_ids = set()
        series = self.lookup_entity(series_id, "series", "release-group-rels")
        rg_ids = [r["release_group"]["id"] for r in series["relations"]]
        logger.info(f"Series has {len(rg_ids)} release-groups. {series_id} {rg_ids}")

        [r_ids.update(self.get_release_ids_by_release_group_id(rg_id)) for rg_id in rg_ids]
        logger.info(f"Series has {len(r_ids)} releases. {series_id}")
        logger.debug(r_ids)
        return r_ids

    def get_release_ids_by_release_group_id(self, rg_id: str) -> set[str]:
        """
        给定 release-group mbid 获取 release mbid 集合。
        """
        release_group = self.lookup_entity(rg_id, "release-group", "releases")
        r_ids = set(r["id"] for r in release_group["releases"])
        logger.info(f"Release-group has {len(r_ids)} releases. {rg_id}")
        logger.debug(r_ids)
        return r_ids

    def get_album_by_release_id(self, release_id: str) -> list[Album]:
        """
        给定 release mbid 获取 Album 模型列表。
        """
        logger.info(f"Will get album. {release_id}")
        release = self._get_release_with_recordings(release_id)

        albums = self._build_album_from_release(release)
        logger.info(f"Got {len(albums)} albums from release {release_id}.")
        logger.debug(albums)
        return albums

    def lookup_entity(self, mbid: str, entity_type: str, inc: str = "") -> dict:
        """
        调用 lookup api 。
        """
        url = f"{self.ROOT_URL}/{entity_type}/{mbid}?fmt=json&inc={inc}"
        logger.info(f"Lookup {entity_type}. {url}")

        resp = self._scraper_get(url)
        return resp.json()

    # ---------- helpers ----------

    def _browse_recordings_of_release(self, release_id: str) -> list[dict]:
        """
        浏览 release 的所有 recordings 。
        """
        recordings = []
        limit, offset = 100, 0

        while True:
            url = f"{self.ROOT_URL}/recording?release={release_id}&fmt=json&inc=artist-credits&limit={limit}&offset={offset}"
            logger.info(f"Browse recordings of release. {url}")

            resp = self._scraper_get(url)

            browse = resp.json()
            recordings.extend(browse["recordings"])
            logger.info(f"This page has {len(browse["recordings"])} recordings. {limit} {offset}")

            if browse["recording-count"] <= offset + limit:
                logger.info(f"Reached the last page. {limit} {offset}")
                break

            offset += limit
            logger.info(f"Not the last page. {limit} {offset}")

        logger.info(f"Got {len(recordings)} recordings of release {release_id}.")
        return recordings

    def _get_release_with_recordings(self, release_id: str) -> dict:
        """
        获取带有 recordings 信息的 release 。
        """
        release = self.lookup_entity(release_id, "release", "recordings+labels")
        recordings = self._browse_recordings_of_release(release_id)

        _dict = {r["id"]: r for r in recordings}

        for media in release["media"]:
            for track in media.get("tracks", []):
                track["recording"].update(_dict[track["recording"]["id"]])

        logger.info(f"Updated release recordings.")
        return release

    @staticmethod
    def _build_album_from_release(release: dict) -> list[Album]:
        """
        从带有 recordings 信息的 release 中构造 Album 模型列表。
        """
        catnos = [l["catalog-number"].strip() for l in release["label-info"] if l["catalog-number"]]
        # 过滤 catno
        # https://beta.musicbrainz.org/release/210828ef-334b-404e-8e9b-41383951b215 catnos 重复
        catnos = list(set(c for c in catnos if c not in {"", "[none]"}))

        date = release.get("date", "")
        # 处理 2011-0?-14
        if "?" in date:
            date = "-".join(date.split("?")[0].split("-")[:-1])

        title = release["title"]

        discs = sorted(MusicBrainzScraper._build_disc_from_release(release), key=lambda d: d.discnumber)

        url = MusicBrainzScraper.RELEASE_PAGE_URL.format(release["id"])
        return split_multi_disc_album(catnos, date, title, discs, url)

    @staticmethod
    def _build_disc_from_release(release: dict) -> list[Disc]:
        """
        从带有 recordings 信息的 release 中构造 Disc 模型列表。
        """
        disc_models = []
        for media in release["media"]:
            track_models = []

            for track in media.get("tracks", []):
                track_model = Track(tracknumber=track["position"],title=track["title"],
                    artist="".join(itertools.chain(*[[c["name"], c["joinphrase"]] for c in track["recording"]["artist-credit"]])))
                track_models.append(track_model)
            disc_model = Disc(discnumber=media["position"], title=media["title"], tracks=track_models)
            logger.info(f"Got {len(track_models)} tracks. {[t.title for t in track_models]}")
            logger.info(f"Got disc {disc_model.discnumber} {disc_model.title}.")
            disc_models.append(disc_model)

        logger.info(f"Got {len(disc_models)} discs from release. {[d.title for d in disc_models]}")
        return disc_models

