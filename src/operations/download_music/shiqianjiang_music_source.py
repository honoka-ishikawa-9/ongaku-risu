"""聆澜音源(赞助版) handleGetMusicUrl 业务逻辑翻译"""

import time
import uuid

import requests

from src.core.settings import g_settings
from src.utils import RateLimiter, retry

API_URL = "https://source.shiqianjiang.cn/api"

MUSIC_QUALITY = {
    "kg": ["128k", "320k", "flac", "flac24bit", "hires", "atmos", "master"],
    "kw": ["128k", "320k", "flac", "flac24bit", "hires"],
    "mg": ["128k", "320k", "flac", "flac24bit", "hires"],
    "tx": ["128k", "320k", "flac", "flac24bit", "hires", "atmos", "atmos_plus", "master"],
    "wy": ["128k", "320k", "flac", "flac24bit", "hires", "atmos", "master"],
}


# 每60秒最多50次
_rate_limiter = RateLimiter(interval=1.5)


@retry(retries=3, delay=2)
@_rate_limiter
def handle_get_music_url(source: str, music_info: str, quality: str) -> str:
    if not g_settings.shiqianjiang_api_key:
        raise RuntimeError("API_KEY 不存在")
    if source not in MUSIC_QUALITY:
        raise RuntimeError(f"不支持的音源: {source}")
    if not music_info:
        raise RuntimeError("音乐 ID 不存在")

    request_id = f"{int(time.time() * 1000)}-{uuid.uuid4().hex[:8]}"
    request_url = (
        f"{API_URL}/music/url"
        f"?source={source}&songId={music_info}&quality={quality}"
    )
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "lx-music-request/2.0",
        "X-Request-ID": request_id,
        "X-API-Key": g_settings.shiqianjiang_api_key
    }

    response = requests.get(request_url, headers=headers, timeout=20, allow_redirects=True)

    try:
        body = response.json()
    except ValueError:
        raise RuntimeError(f"响应非 JSON: {response.text[:200]}")

    code = body.get("code")

    if response.status_code != 200 and response.status_code is not None:
        raise RuntimeError(body.get("message") or f"HTTP {response.status_code}")
    if code in (0, 200):
        if not body.get("url"):
            raise RuntimeError("服务端返回成功但没有 url")
        return body["url"]
    if code == 403:
        raise RuntimeError("权限不足或 Key 失效")
    if code == 429:
        raise RuntimeError("请求过速，请稍后再试")
    raise RuntimeError(body.get("message") or f"服务端错误: {code}")



