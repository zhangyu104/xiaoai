"""轻量级异步 HTTP 客户端封装：优先使用 httpx，缺失时自动回落 Python 标准库 urllib。"""

from __future__ import annotations

import asyncio
import base64
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, AsyncIterator, Dict, Optional, Tuple

try:
    import httpx  # type: ignore

    HAS_HTTPX = True
except ImportError:
    httpx = None  # type: ignore
    HAS_HTTPX = False

DEFAULT_USER_AGENT = "LX04-Elderly-Radio/1.0 (+https://github.com/zhangyu104/xiaoai)"


def _build_url(url: str, params: Optional[Dict[str, Any]] = None) -> str:
    if not params:
        return url
    filtered = {k: v for k, v in params.items() if v is not None}
    if not filtered:
        return url
    query = urllib.parse.urlencode(filtered)
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}{query}"


def _build_headers(
    headers: Optional[Dict[str, str]] = None,
    auth: Optional[Tuple[str, str]] = None,
) -> Dict[str, str]:
    merged = {"User-Agent": DEFAULT_USER_AGENT}
    if headers:
        merged.update(headers)
    if auth and auth[0]:
        token = base64.b64encode(f"{auth[0]}:{auth[1]}".encode("utf-8")).decode("ascii")
        merged["Authorization"] = f"Basic {token}"
    return merged


async def http_request_json(
    method: str,
    url: str,
    headers: Optional[Dict[str, str]] = None,
    params: Optional[Dict[str, Any]] = None,
    json_body: Optional[Dict[str, Any]] = None,
    auth: Optional[Tuple[str, str]] = None,
    timeout: float = 10.0,
) -> Tuple[int, Any]:
    """发起异步 HTTP 请求并解析 JSON 响应，返回 (status_code, parsed_json)。"""
    if HAS_HTTPX and httpx is not None:
        httpx_auth = auth if (auth and auth[0]) else None
        req_headers = {"User-Agent": DEFAULT_USER_AGENT}
        if headers:
            req_headers.update(headers)
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            resp = await client.request(
                method=method.upper(),
                url=url,
                headers=req_headers,
                params=params,
                json=json_body,
                auth=httpx_auth,
            )
            data = resp.json() if resp.content else {}
            return resp.status_code, data

    def _sync_request() -> Tuple[int, Any]:
        target_url = _build_url(url, params)
        req_headers = _build_headers(headers, auth)
        data_bytes = None
        if json_body is not None:
            data_bytes = json.dumps(json_body, ensure_ascii=False).encode("utf-8")
            req_headers.setdefault("Content-Type", "application/json; charset=utf-8")
        req = urllib.request.Request(
            target_url,
            data=data_bytes,
            headers=req_headers,
            method=method.upper(),
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                parsed = json.loads(raw.decode("utf-8")) if raw else {}
                return int(resp.status), parsed
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            try:
                parsed = json.loads(raw.decode("utf-8")) if raw else {"detail": str(exc)}
            except ValueError:
                parsed = {"detail": raw.decode("utf-8", errors="ignore")}
            return int(exc.code), parsed

    return await asyncio.to_thread(_sync_request)


async def http_probe(url: str, timeout: float = 6.0) -> Dict[str, Any]:
    """探测音频源 URL 的可达性、状态码、内容类型、是否 HLS 与耗时。"""
    started = time.monotonic()
    is_hls_url = ".m3u8" in url.lower()

    if HAS_HTTPX and httpx is not None:
        try:
            async with httpx.AsyncClient(
                timeout=timeout,
                follow_redirects=True,
                headers={"User-Agent": DEFAULT_USER_AGENT},
            ) as client:
                async with client.stream("GET", url) as resp:
                    ctype = resp.headers.get("content-type", "")
                    sample = b""
                    async for chunk in resp.aiter_bytes():
                        sample = chunk[:256]
                        break
                    latency_ms = int((time.monotonic() - started) * 1000)
                    is_hls = (
                        is_hls_url
                        or "mpegurl" in ctype.lower()
                        or sample.lstrip().startswith(b"#EXTM3U")
                    )
                    return {
                        "url": url,
                        "ok": 200 <= resp.status_code < 400,
                        "status_code": resp.status_code,
                        "content_type": ctype,
                        "is_hls": is_hls,
                        "latency_ms": latency_ms,
                        "error": None if resp.status_code < 400 else f"HTTP {resp.status_code}",
                    }
        except Exception as exc:
            return {
                "url": url,
                "ok": False,
                "status_code": None,
                "content_type": "",
                "is_hls": is_hls_url,
                "latency_ms": int((time.monotonic() - started) * 1000),
                "error": str(exc),
            }

    def _sync_probe() -> Dict[str, Any]:
        req = urllib.request.Request(url, headers={"User-Agent": DEFAULT_USER_AGENT}, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                ctype = resp.headers.get("Content-Type", "")
                sample = resp.read(256)
                latency_ms = int((time.monotonic() - started) * 1000)
                is_hls = (
                    is_hls_url
                    or "mpegurl" in ctype.lower()
                    or sample.lstrip().startswith(b"#EXTM3U")
                )
                return {
                    "url": url,
                    "ok": 200 <= resp.status < 400,
                    "status_code": int(resp.status),
                    "content_type": ctype,
                    "is_hls": is_hls,
                    "latency_ms": latency_ms,
                    "error": None,
                }
        except urllib.error.HTTPError as exc:
            return {
                "url": url,
                "ok": False,
                "status_code": int(exc.code),
                "content_type": "",
                "is_hls": is_hls_url,
                "latency_ms": int((time.monotonic() - started) * 1000),
                "error": f"HTTP {exc.code}",
            }
        except Exception as exc:
            return {
                "url": url,
                "ok": False,
                "status_code": None,
                "content_type": "",
                "is_hls": is_hls_url,
                "latency_ms": int((time.monotonic() - started) * 1000),
                "error": str(exc),
            }

    return await asyncio.to_thread(_sync_probe)


async def open_direct_audio_stream(
    url: str,
    chunk_size: int = 16384,
    timeout: float = 10.0,
) -> Tuple[str, AsyncIterator[bytes]]:
    """打开非 HLS 直连音频流，返回 (content_type, async_chunk_iterator)，绝不落盘。"""
    if HAS_HTTPX and httpx is not None:
        client = httpx.AsyncClient(
            timeout=httpx.Timeout(connect=timeout, read=20.0, write=10.0, pool=10.0),
            follow_redirects=True,
            headers={"User-Agent": DEFAULT_USER_AGENT},
        )
        stream_cm = client.stream("GET", url)
        resp = await stream_cm.__aenter__()
        try:
            if resp.status_code >= 400:
                raise RuntimeError(f"Upstream HTTP {resp.status_code}")
            ctype = resp.headers.get("content-type", "audio/mpeg")
            if "mpegurl" in ctype.lower():
                raise ValueError("Upstream returned HLS playlist instead of audio stream")
        except Exception:
            await stream_cm.__aexit__(None, None, None)
            await client.aclose()
            raise

        async def _iter_httpx() -> AsyncIterator[bytes]:
            try:
                async for chunk in resp.aiter_bytes(chunk_size=chunk_size):
                    if chunk:
                        yield chunk
            finally:
                await stream_cm.__aexit__(None, None, None)
                await client.aclose()

        return ctype, _iter_httpx()

    def _open_urllib():
        req = urllib.request.Request(url, headers={"User-Agent": DEFAULT_USER_AGENT}, method="GET")
        resp = urllib.request.urlopen(req, timeout=timeout)
        if resp.status >= 400:
            status = resp.status
            resp.close()
            raise RuntimeError(f"Upstream HTTP {status}")
        ctype = resp.headers.get("Content-Type", "audio/mpeg")
        if "mpegurl" in ctype.lower():
            resp.close()
            raise ValueError("Upstream returned HLS playlist instead of audio stream")
        return resp, ctype

    resp, ctype = await asyncio.to_thread(_open_urllib)

    async def _iter_urllib() -> AsyncIterator[bytes]:
        try:
            while True:
                chunk = await asyncio.to_thread(resp.read, chunk_size)
                if not chunk:
                    break
                yield chunk
        finally:
            try:
                await asyncio.to_thread(resp.close)
            except Exception:
                pass

    return ctype, _iter_urllib()
