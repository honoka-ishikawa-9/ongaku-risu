
import time
import json
import threading
import requests
import concurrent.futures
from typing import Any


class ProxyResponse:
    """类似 requests.Response"""

    def __init__(self, status_code: int, headers: dict, url: str, text: str) -> None:
        self.status_code = status_code
        self.headers = headers
        self.url = url
        self.text = text


class WorkerProxy:
    """Cloudflare Worker 批量代理"""

    def __init__(self, worker_url: str, max_interval: int = 10.0, batch_threshold: int = 10) -> None:
        """
        :param worker_url: Cloudflare Worker 的完整 URL
        :param max_interval: 最大等待时间（秒）
        :param batch_threshold: 达到多少个请求立刻发送批处理
        """
        self.worker_url = worker_url
        self.max_interval = max_interval
        self.batch_threshold = batch_threshold

        self._queue = []
        self._cond = threading.Condition()

        # 后台守护线程 负责统一发送批量请求
        self._thread = threading.Thread(target=self._dispatch, daemon=True)
        self._thread.start()

    def _dispatch(self) -> None:
        """
        后台分发
        """
        while True:
            with self._cond:
                # 阻塞等待，直到队列中有数据
                while not self._queue:
                    self._cond.wait()

                # 队列有数据了，等待时间或数量阈值
                start_time = time.time()
                while len(self._queue) < self.batch_threshold:
                    remaining_time = self.max_interval - (time.time() - start_time)
                    if remaining_time <= 0:
                        break
                    # 等待剩余时间或直到有新请求加入被唤醒
                    self._cond.wait(timeout=remaining_time)

                # 截取当前批次并从原队列中移除
                batch = self._queue[:self.batch_threshold]
                self._queue = self._queue[self.batch_threshold:]

            # 释放锁后执行网络请求
            self._send_batch(batch)

    def _send_batch(self, batch) -> None:
        """
        批处理请求，并将结果分发给对应的 Future
        """
        payload = []
        for req_dict, _ in batch:
            payload.append(req_dict)

        try:
            # 发往 Cloudflare Worker
            response = requests.post(self.worker_url, json=payload)
            response.raise_for_status()
            results = response.json()
            
            # 匹配结果并唤醒调用方
            for (req_dict, future), res_dict in zip(batch, results):
                proxy_resp = ProxyResponse(
                    status_code=res_dict.get("status_code", -1),
                    headers=res_dict.get("headers", {}),
                    url=res_dict.get("url", req_dict["url"]),
                    text=res_dict.get("text", "")
                )
                future.set_result(proxy_resp)

        except Exception as e:
            # 如果 Worker 挂了或者网络错误，通知所有被阻塞的调用抛出异常
            for _, future in batch:
                future.set_exception(e)

    def request(self, method: str, url: str, headers: dict = None, body: str = None, cookies: dict = None) -> ProxyResponse:
        # 浅拷贝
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

        # future.result() 阻塞当前线程，直到后台线程调用 set_result 或 set_exception
        return future.result()

    def get(self, url: str, headers: dict = None, cookies: dict = None) -> ProxyResponse:
        """
        类似 requests.get。
        """
        return self.request("GET", url, headers=headers, cookies=cookies)

    def post(self, url: str, headers: dict = None, data: Any = None, cookies: dict = None) -> ProxyResponse:
        """
        类似 requests.post。
        """
        body = None if data is None else json.dumps(data)
        return self.request("POST", url, headers=headers, body=body, cookies=cookies)


