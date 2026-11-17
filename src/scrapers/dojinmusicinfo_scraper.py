import re
from typing import Optional

from lxml import etree
import uncurl

from src.core.basemodels import Album, Track
from src.core.exception import OngakuException
from src.core.logger import logger
from src.scrapers._scraper import _Scraper


class DojinMusicInfoScraper(_Scraper):

    NAME = "dojinmusicinfo"

    ROOT_URL = "https://www.dojin-music.info"
    ARTIST_PAGE_URL = f"{ROOT_URL}/artist/{{}}"
    CIRCLE_PAGE_URL = f"{ROOT_URL}/circle/{{}}"
    CD_PAGE_URL = f"{ROOT_URL}/cd/{{}}"

    def __init__(self, curl_command: str) -> None:
        """
        :param curl_command: single line curl (bash) command
        """
        super().__init__()
        context = uncurl.parse_context(curl_command)
        self.headers, self.cookies = context.headers, context.cookies
        self.headers.pop("cookie", None)

    def _get_page_content(self, url: str) -> str:
        """
        获取 url 页面内容。
        """
        logger.info(f"Will get page. {url}")
        resp = self._scraper_get(url, headers=self.headers, cookies=self.cookies)

        keyword = "同人音楽info"
        if keyword not in resp.text:
            logger.error(f"Response page not contain keyword. {url}")
            raise OngakuException("cookies invalid.")

        return resp.text

    def get_latest_cd_id(self) -> str:
        """
        获取最新的 cd id 。
        """
        url = self.ROOT_URL
        content = self._get_page_content(url)

        html: etree._Element = etree.HTML(content)
        hrefs = html.xpath("//main/div/main//a/@href")
        cd_ids = list(filter(str.isdigit, (h.split("/")[-1] for h in hrefs if "/cd/" in h)))
        latest_id = max(cd_ids, key=int)
        logger.info(f"Got latest cd id. {latest_id}")
        return latest_id

    def get_cd_ids_by_artist_id(self, artist_id: str) -> set[str]:
        """
        从 artist 页面获取 cd id 集合。
        """
        url = self.ARTIST_PAGE_URL.format(artist_id)
        content = self._get_page_content(url)

        html: etree._Element = etree.HTML(content)
        article = html.xpath("//div[@id='artist_detail']/article")[0]
        cd_urls = article.xpath(".//a/@href")
        cd_urls = [u for u in cd_urls if "cd/" in u]
        cd_ids = set(u.split("cd/")[1] for u in cd_urls)
        logger.info(f"Got {len(cd_ids)} cd ids from artist {artist_id}.")
        logger.debug(cd_ids)
        return cd_ids

    def get_cd_ids_by_circle_id(self, circle_id: str) -> set[str]:
        """
        从 circle 页面获取 cd id 集合。
        """
        url = self.CIRCLE_PAGE_URL.format(circle_id)
        content = self._get_page_content(url)

        html: etree._Element = etree.HTML(content)
        detail_ul = html.xpath("//ul[@id='circle_detail_cdList']")[0]
        cd_urls = detail_ul.xpath(".//a/@href")
        cd_urls = [u for u in cd_urls if "cd/" in u]
        cd_ids = set(u.split("cd/")[1] for u in cd_urls)
        logger.info(f"Got {len(cd_ids)} cd ids from circle {circle_id}.")
        logger.debug(cd_ids)
        return cd_ids

    def get_album_by_cd_id(self, cd_id: str) -> Optional[Album]:
        """
        从 cd 页面获取 Album 模型。
        """
        url = self.CD_PAGE_URL.format(cd_id)
        content = self._get_page_content(url)

        invalid_message = "お探しのページは存在しません"
        if invalid_message in content:
            logger.warning(f"CD is invalid. {url}")
            return None

        html: etree._Element = etree.HTML(content)
        album_title = html.xpath("//h1[contains(@class, 'title')]")[0].xpath("string(.)")
        date = self._get_date(html)

        album = Album(catalognumber="", date=date, album=album_title, 
                      tracks=self._get_tracks(html), links=(url,))

        logger.info(f"Got album from cd id {cd_id}. {album.album}")
        logger.debug(f"{album}")
        return album

    # ---------- helpers ----------

    @staticmethod
    def _get_tracks(html: etree._Element) -> list[Track]:
        """
        从 html 元素获取 Track 模型列表。
        """
        tracks = []
        for i, li in enumerate(html.xpath("//ul[@id='cd_detail_songList']/li")):
            title = li.xpath(".//dt")[0].xpath("string(.)").strip()
            artist = DojinMusicInfoScraper._get_track_artist(li)
            tracks.append(Track(tracknumber=i+1, title=title, artist=artist))

        logger.info(f"Got {len(tracks)} tracks. {[t.title for t in tracks]}")
        return tracks

    @staticmethod
    def _get_track_artist(li: etree._Element) -> list[Track]:
        """
        从 li 元素获取 Track 模型列表。
        """
        string = li.xpath(".//dd")[0].xpath("string(.)")
        # 去除 换行符，制表符
        string = " ".join(string.split())
        logger.debug(f"Got artist string. {string}")

        # 关键字 https://www.dojin-music.info/cd/6336
        keywords = ["全部", "歌", "作詞", "作曲", "編曲"]
        key_pattern = "|".join(map(re.escape, keywords))

        # 匹配 键和值
        pattern = rf"({key_pattern})：(.*?)(?=\s(?:{key_pattern})：|$)"

        info = dict(re.findall(pattern, string))
        logger.debug(f"Got artist info. {info}")

        # 按优先顺序
        artist = info.get("歌", "") or info.get("全部", "") or info.get("作曲", "") or info.get("編曲", "") or string
        artist = artist.strip()
        logger.info(f"Got artist. {artist}")
        return artist

    @staticmethod
    def _get_date(html: etree._Element) -> str:
        """
        从 html 元素获取 date 信息。
        """
        # 没有日期 header https://www.dojin-music.info/cd/164
        header = html.xpath("//div[@id='cd_detail']//div[contains(@class, 'header')]")
        if not header:
            return ""

        detail = header[0].xpath("string(.)")
        search = re.search(r"頒布開始日：([0-9/]+)", detail)
        if not search:
            logger.warning(f"Failed to find date string. {detail}")
            return ""
        # 2008/12/29 -> 2018-12-05
        date = search.group(1).replace("/", "-")
        logger.info(f"Got date. {date}")
        return date




