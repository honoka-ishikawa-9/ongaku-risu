import concurrent.futures
import json
import threading
import time
from typing import Any, Optional

import requests


class ProxyResponse:
    """Like requests.Response."""

    def __init__(self, status_code: int, headers: dict, url: str, text: str) -> None:
        self.status_code = status_code
        self.headers = headers
        self.url = url
        self.text = text


class RequestProxy:
    """Batch request proxy based on Cloudflare Worker."""

    def __init__(self, worker_url: str, waiting_time: int | float = 5, batch_threshold: int = 10) -> None:
        """
        :param worker_url: Cloudflare Worker full URL
        :param waiting_time: The request is executed after `waiting_time`, even if the `batch_threshold` is not reached.
        :param batch_threshold: The request is executed if the `batch_threshold` is reached.
        """
        self.worker_url = worker_url
        self.waiting_time = waiting_time
        self.batch_threshold = batch_threshold

        self._queue = []
        self._cond = threading.Condition()

        # background daemon thread, sending batch requests
        self._thread = threading.Thread(target=self._dispatch, daemon=True)
        self._thread.start()

    def get(self, url: str, headers: Optional[dict] = None, cookies: Optional[dict] = None) -> ProxyResponse:
        """
        Like requests.get。
        """
        return self._request("GET", url, headers=headers, cookies=cookies)

    def post(self, url: str, 
             headers: Optional[dict] = None, data: Any = None, cookies: Optional[dict] = None) -> ProxyResponse:
        """
        Like requests.post。
        """
        body = None if data is None else json.dumps(data)
        return self._request("POST", url, headers=headers, body=body, cookies=cookies)

    def _dispatch(self) -> None:
        while True:
            with self._cond:
                # Block and wait until there are requests in queue
                while not self._queue:
                    self._cond.wait()

                # a request was added in
                # wait for `waiting_time` or `batch_threshold`
                start_time = time.time()
                while len(self._queue) < self.batch_threshold:
                    remaining_time = self.waiting_time - (time.time() - start_time)
                    if remaining_time <= 0:
                        break
                    # wait for remaining time or until a new request added in
                    self._cond.wait(timeout=remaining_time)

                batch = self._queue[:self.batch_threshold]
                self._queue = self._queue[self.batch_threshold:]

            # witout the lock, execute batch network request
            self._send_batch(batch)

    def _send_batch(self, batch) -> None:
        payload = []
        for req_dict, _ in batch:
            payload.append(req_dict)

        try:
            # send to Cloudflare Worker
            response = requests.post(self.worker_url, json=payload)
            results = response.json()

            # set the result for each thread
            for (req_dict, future), result in zip(batch, results):
                proxy_resp = ProxyResponse(
                    status_code=result.get("status_code", -1),
                    headers=result.get("headers", {}),
                    url=result.get("url", req_dict["url"]),
                    text=result.get("text", "")
                )
                future.set_result(proxy_resp)

        except Exception as e:
            # set exception for each thread if a batch request failed
            for _, future in batch:
                future.set_exception(e)

    def _request(self, method: str, url: str, 
                headers: Optional[dict] = None, body: Optional[str] = None, cookies: Optional[dict] = None
                ) -> ProxyResponse:
        # shallow copy headers
        request_headers = headers.copy() if headers else {}
        if cookies:
            cookie_str = "; ".join([f"{k}={v}" for k, v in cookies.items()])
            request_headers["Cookie"] = cookie_str

        req_dict = {
            "url": url,
            "method": method.upper(),
            "headers": request_headers or {},
            "body": body or ""
        }

        future = concurrent.futures.Future()

        with self._cond:
            self._queue.append((req_dict, future))
            self._cond.notify()

        # block the current thread until the background thread calls `set_result` or `set_exception`
        return future.result()


