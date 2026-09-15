from typing import Literal

import requests

from src.core.cache import g_request_cache, _make_key
from src.utils import retry, RateLimiter


class RequestScraper:

    # 仅用于内部标识 
    NAME = ""

    # 请求 间隔 秒
    _REQUEST_INTERVAL = 1.5
    # 请求 超时 秒
    _REQUEST_TIMEOUT = 8
    # 请求 重试 次
    _REQUEST_RETRY_TIMES = 5
    # 请求 重试间隔 秒
    _REQUEST_RETRY_DELAY = 5
    # 请求 请求头
    _REQUEST_HEADERS = None
    # 请求 缓存 秒
    _REQUEST_CACHED_TIME = 24 * 60 * 60

    def __init__(self) -> None:
        # 请求 速率限制器
        self.__rate_limiter = RateLimiter(interval=self._REQUEST_INTERVAL)
        # 封装 request.get 方法
        self.__request_get = retry(self._REQUEST_RETRY_TIMES, self._REQUEST_RETRY_DELAY)(self.__rate_limiter(requests.get))
        # 封装 request.post 方法
        self.__request_post = retry(self._REQUEST_RETRY_TIMES, self._REQUEST_RETRY_DELAY)(self.__rate_limiter(requests.post))
        # 控制是否使用缓存 标记变量
        self.use_cache: bool = True

    def _scraper_get(self, url: str, **kwargs) -> requests.Response:
        return self.__scraper_request("get", url, **kwargs)

    def _scraper_post(self, url: str, **kwargs) -> requests.Response:
        return self.__scraper_request("post", url, **kwargs)

    def __scraper_request(self, method: Literal["get", "post"], url: str, **kwargs) -> requests.Response:
        """
        Scraper 网络请求。
        """
        key = _make_key(method, url, kwargs)
        result = g_request_cache.get(key) if self.use_cache else None
        if result is None:
            if "timeout" not in kwargs: kwargs["timeout"] = self._REQUEST_TIMEOUT
            if "headers" not in kwargs: kwargs["headers"] = self._REQUEST_HEADERS
            func = self.__request_get if method == "get" else self.__request_post
            result = func(url, **kwargs)
            self.use_cache and g_request_cache.set(key, result, expire=self._REQUEST_CACHED_TIME)

        return result

