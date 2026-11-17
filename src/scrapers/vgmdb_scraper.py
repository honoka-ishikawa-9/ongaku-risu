import itertools
import json
import re

from lxml import etree
import uncurl

from src.core.basemodels import Album, Disc, Track
from src.core.exception import OngakuException
from src.core.logger import logger
from src.scrapers._common import split_multi_disc_album
from src.scrapers._scraper import _Scraper


class VGMdbScraper(_Scraper):

    NAME = "vgmdb"

    ROOT_URL = "https://vgmdb.net"
    PRODUCT_PAGE_URL = f"{ROOT_URL}/product/{{}}"
    ARTIST_PAGE_URL = f"{ROOT_URL}/artist/{{}}"
    ALBUM_PAGE_URL = f"{ROOT_URL}/album/{{}}"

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

        keyword = "Site code and design copyright VGMdb.net"
        if keyword not in resp.text:
            logger.error(f"Response page not contain keyword. {url}")
            raise OngakuException("cookies invalid.")

        return resp.text

    def get_latest_album_id(self) -> str:
        """
        获取最新的 album id 。
        """
        url = self.ROOT_URL
        html: etree._Element = etree.HTML(self._get_page_content(url))
        hrefs = html.xpath("//div[@class='page']//td[@id='rightcolumn']/div[2]//a/@href")
        album_ids = list(filter(str.isdigit, (h.split("/")[-1] for h in hrefs if "vgmdb.net/album/" in h)))
        latest_id = max(album_ids, key=int)
        logger.info(f"Got latest album id. {latest_id}")
        return latest_id

    def get_product_ids_by_franchise_id(self, franchise_id: str) -> set[str]:
        """
        从 franchise 页面获取 product id 集合。
        """
        url = self.PRODUCT_PAGE_URL.format(franchise_id)
        html: etree._Element = etree.HTML(self._get_page_content(url))
        table = html.xpath("//div[@id='collapse_sub']/div/table")[0]
        product_urls = [a.xpath("@href")[0] for a in table.iter("a")]
        product_urls = [u for u in product_urls if "product/" in u]
        product_ids = set(u.split("product/")[1].strip("/") for u in product_urls)

        logger.info(f"Got {len(product_ids)} product ids from franchise {franchise_id}.")
        logger.debug(product_ids)
        return product_ids

    def get_album_ids_by_search_url(self, url: str) -> set[str]:
        """
        从搜索页面获取 album id 集合。
        """
        html: etree._Element = etree.HTML(self._get_page_content(url))
        album_urls: list[str] = html.xpath("//div[@id='albumresults']/table/tbody/tr/td/a/@href")
        album_ids = set(u.split("album/")[1].strip("/") for u in album_urls if "album/" in u)

        logger.info(f"Got {len(album_ids)} album ids from page {url}.")
        logger.debug(album_ids)
        return album_ids

    def get_album_ids_by_product_id(self, product_id: str) -> set[str]:
        """
        从 product 页面获取 album id 集合。
        """
        url = self.PRODUCT_PAGE_URL.format(product_id)
        html: etree._Element = etree.HTML(self._get_page_content(url))
        album_urls: list[str] = html.xpath("//div[@id='discotable']/table/tbody/tr/td/a/@href")
        album_ids = set(u.split("album/")[1].strip("/") for u in album_urls)

        logger.info(f"Got {len(album_ids)} album ids from product {product_id}.")
        logger.debug(album_ids)
        return album_ids

    def get_album_ids_by_artist_id(self, artist_id: str) -> set[str]:
        """
        从 artist 页面获取 album id 集合。
        """
        url = self.ARTIST_PAGE_URL.format(artist_id)
        html: etree._Element = etree.HTML(self._get_page_content(url))
        album_urls: list[str] = html.xpath("//div[@id='discotable']/table/tbody/tr/td/a/@href")
        album_ids = set(u.split("album/")[1].strip("/") for u in album_urls)

        logger.info(f"Got {len(album_ids)} album ids from artist {artist_id}.")
        logger.debug(album_ids)
        return album_ids

    def get_albums_by_album_id(self, album_id: str) -> list[Album]:
        """
        从 album 页面获取 Album 模型列表。
        """
        url = self.ALBUM_PAGE_URL.format(album_id)
        content = self._get_page_content(url)

        invalid_message = "This album could not be displayed."
        if invalid_message in content:
            logger.warning(f"Album is invalid. {url}")
            return []

        html: etree._Element = etree.HTML(content)
        album_title = html.xpath("//div[@id='innermain']//h1//span[@class='albumtitle' and @style='display:inline']"
                                 )[0].xpath("string(.)").strip("/ ")

        info_table = html.xpath("//div[@id='rightfloat']//table[@id='album_infobit_large']")[0]
        album_info = self._get_album_info(info_table)
        date = self._convert_date(album_info.get("Release Date", ""))
        catalognumber = album_info.get("Catalog Number", "")

        # 音轨信息优先顺序：日语 > 罗马字 > 默认首个
        tl_id: etree._Element = html.xpath("//ul[@class='tabnav']//a[text()='Japanese']/@rel") \
            or html.xpath("//ul[@class='tabnav']//a[text()='Romaji']/@rel") \
            or html.xpath("//ul[@class='tabnav']//a[1]/@rel")

        # tracklist 为空 https://vgmdb.net/album/105234
        if not tl_id:
            logger.warning(f"No tracklist span. {url}")
            albums = split_multi_disc_album([catalognumber], date, album_title, [], url)
        else:
            tl_span: etree._Element = html.xpath(f"//span[@class='tl' and @id='{tl_id[0]}']")[0]
            discs = self._get_discs(tl_span)
            albums = split_multi_disc_album([catalognumber], date, album_title, discs, url)

        logger.info(f"Got {len(albums)} albums from album {album_id}.")
        logger.debug(albums)
        return albums

    # ---------- helpers ----------

    @staticmethod
    def _get_album_info(info_table: etree._Element) -> dict:
        """
        从 info_table 元素获取专辑信息。
        """
        table = [list(tr.iterchildren("td")) for tr in info_table.xpath("/tbody/tr | ./tr")]
        infos = {tds[0].xpath("string(.)").strip(): tds[1].xpath("string(.)").strip() for tds in table if tds}
        logger.debug(f"Got album info. {json.dumps(infos, ensure_ascii=False)}")

        # catno 元素包含多余信息 https://vgmdb.net/album/144196
        if "Catalog Number" in infos:
            infos["Catalog Number"] = infos["Catalog Number"].split()[0].strip()
        return infos

    def _get_discs(self, tl_span: etree._Element) -> list[Disc]:
        """
        从 tl_span 元素获取 Disc 模型列表。
        """
        logger.info(f"Will get discs.")

        # 选择 table 和 table 的前一个 span 构造 元素列表
        # [span, table, ..., span, table]
        elements = tl_span.xpath(".//table | .//table/preceding-sibling::span[1]")
        logger.info(list(e.tag for e in elements))
        # elements 奇数个 或者 奇数位不是 span 或者 偶数位不是 table
        if len(elements) & 1 or any(e.tag != "table" for e in elements[1::2]) or any(e.tag != "span" for e in elements[::2]):
            raise OngakuException("Failed to parse tracklist span.")

        discs = []
        for i, (span, table) in enumerate(itertools.batched(elements, 2)):
            disc_title = span.xpath("string(.)").strip()
            disc = Disc(discnumber=i+1, title=disc_title, tracks=self._get_tracks(table))
            discs.append(disc)
            logger.info(f"Got disc {disc.discnumber} {[disc.title]}, with {len(disc.tracks)} tracks.")

        logger.info(f"Got {len(discs)} discs. {[d.title for d in discs]}")
        return discs

    @staticmethod
    def _get_tracks(table: etree._Element) -> list[Track]:
        """
        从 table 元素获取 Track 模型列表。
        """
        tracks = []
        # 浏览器渲染 DOM 树时会自动加上 tbody 标签
        for tr in table.xpath("./tbody/tr | ./tr"):
            tds: list[etree._Element] = list(tr.iterchildren("td"))
            if not tds:
                continue
            tracknumber = tds[0].xpath("string(.)").strip()
            # tracknumber 为空白字符 https://vgmdb.net/album/135468 https://vgmdb.net/album/122066
            if not tracknumber:
                continue
            tracknumber = int(tracknumber)
            # track title 为空白字符 https://vgmdb.net/album/151091
            track_title = tds[1].xpath("string(.)").strip()
            if not track_title:
                logger.warning(f"Failed to get track title. {tracknumber, track_title}")
                track_title = "no title"
            tracks.append(Track(tracknumber=tracknumber, title=track_title))
        logger.info(f"Got {len(tracks)} tracks. {[t.title for t in tracks]}")
        return tracks

    @staticmethod
    def _convert_date(date: str) -> str:
        """
        :param date: 如 "Dec 05, 2018", "Dec 2018", "2018"
        :return: 标准格式，如 "2018-12-05"
        """
        if not date:
            return ""
        months = ["_", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        # 匹配 如 "Dec 05, 2018"
        match = re.search(r"(\w{3})\s(\d{2}),\s(\d{4})", date)
        if match and match.group(1) in months:
            return f"{match.group(3)}-{str(months.index(match.group(1))).zfill(2)}-{match.group(2)}"
        # 匹配 如 "Dec 2018"
        match = re.search(r"(\w{3})\s(\d{4})", date)
        if match and match.group(1) in months:
            return f"{match.group(2)}-{str(months.index(match.group(1))).zfill(2)}"
        # 匹配 如 "2018"
        match = re.search(r"(\d{4})", date)
        if match:
            return match.group(1)
        # 返回原始数据
        logger.warning(f"Failed to parse date. {date}")
        return date

