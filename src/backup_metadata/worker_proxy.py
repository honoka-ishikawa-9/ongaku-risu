import requests
import base64
import gzip
import brotli
from typing import List, Dict, Any, Optional
from requests import Session, Request, Response


class WorkerProxyClient:
    def __init__(self, worker_url: str):
        self.worker_url = worker_url
        self.session = Session()  # 用于 prepare request
    
    def _prepare_request(self, method: str, url: str, **kwargs) -> requests.PreparedRequest:
        """利用 requests 内置机制自动 prepare"""
        req = Request(method, url, **kwargs)
        return self.session.prepare_request(req)
    
    def _prepared_to_worker_format(self, prep: requests.PreparedRequest) -> Dict[str, Any]:
        """直接从 PreparedRequest 提取已处理好的字段"""
        body = prep.body
        # 关键修复：如果是 bytes，解码为字符串；如果为 None，保持 None
        if isinstance(body, bytes):
            body = body.decode('utf-8')
        return {
            "url": prep.url,
            "options": {
                "method": prep.method,
                "headers": dict(prep.headers),
                "body": body,  # PreparedRequest 已经把 json/data 都转成 body 字符串了
            }
        }
    
    def _build_response(self, worker_result: Dict[str, Any]) -> Response:
        """将 Worker 返回的数据还原为 requests.Response 对象"""
        resp = Response()
        resp.encoding = "utf-8"
        resp.status_code = worker_result.get("status", 0)
        resp.headers.update(worker_result.get("headers", {}))
        resp.url = worker_result.get("url", "")
        
        # 解码 Base64 body

        if "body" in worker_result and worker_result["body"]:
            content = base64.b64decode(worker_result["body"])
            encoding = worker_result.get("headers", {}).get("Content-Encoding", "")

            if encoding == "gzip":
                content = gzip.decompress(content)
            elif encoding == "br":
                content = brotli.decompress(content)
            elif encoding == "deflate":
                import zlib
                content = zlib.decompress(content)

            resp._content = content
        else:
            resp._content = b""

        return resp
    
    def execute_batch(self, requests_list: List[requests.PreparedRequest]) -> List[Response]:
        """批量执行 PreparedRequest 列表"""
        # 转换为 Worker 需要的格式
        worker_payload = [self._prepared_to_worker_format(req) for req in requests_list]
        
        # 调用 Worker
        resp = requests.post(self.worker_url, json=worker_payload)
        resp.raise_for_status()
        results = resp.json()
        
        # 还原为 Response 对象列表
        return [self._build_response(r) for r in results]
    
    def request(self, method: str, url: str, **kwargs) -> Response:
        """单次请求接口"""
        prep = self._prepare_request(method, url, **kwargs)
        return self.execute_batch([prep])[0]

    # 便捷方法
    def get(self, url: str, **kwargs) -> Response:
        return self.request("GET", url, **kwargs)
    
    def post(self, url: str, **kwargs) -> Response:
        return self.request("POST", url, **kwargs)
    


# 使用示例
client = WorkerProxyClient("https://restless-sun-c358.piyokoanalogue.workers.dev")

# 完全模仿 requests 的用法，PreparedRequest 自动处理一切
r1 = client.get("https://httpbin.org/get", params={"foo": "bar"})
r2 = client.post("https://httpbin.org/post", json={"key": "value"})
r3 = client.post("https://httpbin.org/post", data="raw string data")
r4 = client.get("https://httpbin.org/headers", headers={"X-Custom": "header"})

print(r1)
print(r2.text)
print(r3.status_code)




