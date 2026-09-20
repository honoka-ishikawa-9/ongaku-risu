from lxml import etree

from src.core.basemodels import Album
from src.core.logger import logger
from scrape_metadata.scrapers._scraper import _Scraper


class OTOTOYScraper(_Scraper):

    NAME = "ototoy"
    _REQUEST_INTERVAL = 0.25
    _REQUEST_HEADERS = {
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36"
    }

    ROOT_URL = "https://ototoy.jp"
    ALBUM_PAGE_URL = f"{ROOT_URL}/_/default/p/{{}}"

    def _get_page_content(self, url: str) -> str:
        """
        获取 url 页面内容。
        """
        logger.info(f"Will get url. {url}")
        resp = self._scraper_get(url)
        return resp.text

    def get_album_from_album(self, album_id: str) -> Album:
        """
        从 album 页面获取 Album 模型。
        """
        url = self.ALBUM_PAGE_URL.format(album_id)
        content = self._get_page_content(url)

        html: etree._Element = etree.HTML(content)
        album_title = html.xpath("//div[@class='album-box']//h1[@class='album-title']")[0].xpath("string(.)")










