"""XiaoMusic 集成客户端：支持免下载网络电台歌单下发、URL 推流、设备停止与 TTS 语音播报。"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from backend.config import Settings, StationConfig, is_placeholder
from backend.http_client import http_request_json


def build_playlist_json(settings: Settings, stations: List[StationConfig]) -> List[Dict[str, Any]]:
    """生成符合 XiaoMusic `music_list_url` 规范的网络电台歌单（type=radio，不下载存盘）。"""
    base = settings.public_base_url.rstrip("/")
    musics = [
        {
            "name": station.name,
            "url": f"{base}/api/radio/stream/{station.id}",
            "type": "radio",
        }
        for station in stations
    ]
    return [
        {
            "name": "适老电台",
            "musics": musics,
        }
    ]


class XiaoMusicClient:
    def _auth(self, settings: Settings) -> Optional[Tuple[str, str]]:
        if settings.xiaomusic_username and not is_placeholder(settings.xiaomusic_password):
            return (settings.xiaomusic_username, settings.xiaomusic_password)
        return None

    def is_configured(self, settings: Settings) -> bool:
        return bool(
            settings.xiaomusic_base_url
            and not is_placeholder(settings.mi_did)
        )

    async def get_version(self, settings: Settings) -> Dict[str, Any]:
        url = f"{settings.xiaomusic_base_url}/getversion"
        try:
            status, data = await http_request_json(
                "GET",
                url,
                auth=self._auth(settings),
                timeout=4.0,
            )
            return {
                "reachable": 200 <= status < 300,
                "status_code": status,
                "data": data,
            }
        except Exception as exc:
            return {
                "reachable": False,
                "status_code": None,
                "error": str(exc),
            }

    async def get_status(self, settings: Settings) -> Dict[str, Any]:
        configured = self.is_configured(settings)
        base_url = settings.xiaomusic_base_url
        if not base_url:
            return {
                "configured": False,
                "reachable": False,
                "mi_did": "",
                "playback_mode": settings.playback_mode,
                "message": "未配置 XIAOMUSIC_BASE_URL",
            }

        version_res = await self.get_version(settings)
        result: Dict[str, Any] = {
            "configured": configured,
            "reachable": version_res["reachable"],
            "base_url": base_url,
            "public_port": settings.xiaomusic_public_port,
            "mi_did_configured": not is_placeholder(settings.mi_did),
            "playback_mode": settings.playback_mode,
            "disable_download_required": True,
            "version": version_res.get("data"),
        }
        if not version_res["reachable"]:
            result["error"] = version_res.get("error") or f"HTTP {version_res.get('status_code')}"
            result["message"] = "当前未连接 XiaoMusic 服务或设备尚未接入，可在今晚接入 LX04 后联调。"
            return result

        if configured:
            try:
                p_status, p_data = await http_request_json(
                    "GET",
                    f"{base_url}/getplayerstatus",
                    params={"did": settings.mi_did},
                    auth=self._auth(settings),
                    timeout=4.0,
                )
                if p_status == 200:
                    result["player_status"] = p_data
            except Exception as exc:
                result["player_status_error"] = str(exc)

        return result

    async def play_url(self, settings: Settings, stream_url: str, did: str = "") -> Dict[str, Any]:
        target_did = did.strip() or settings.mi_did
        if is_placeholder(target_did):
            return {"ok": False, "error": "MI_DID 未配置"}
        url = f"{settings.xiaomusic_base_url}/playurl"
        status, data = await http_request_json(
            "GET",
            url,
            params={"did": target_did, "url": stream_url},
            auth=self._auth(settings),
            timeout=6.0,
        )
        return {"ok": 200 <= status < 300, "status_code": status, "data": data}

    async def stop_device(self, settings: Settings, did: str = "") -> Dict[str, Any]:
        target_did = did.strip() or settings.mi_did
        if is_placeholder(target_did):
            return {"ok": False, "error": "MI_DID 未配置"}
        url = f"{settings.xiaomusic_base_url}/device/stop"
        status, data = await http_request_json(
            "POST",
            url,
            json_body={"did": target_did},
            auth=self._auth(settings),
            timeout=6.0,
        )
        return {"ok": 200 <= status < 300, "status_code": status, "data": data}

    async def play_tts(self, settings: Settings, text: str, did: str = "") -> Dict[str, Any]:
        target_did = did.strip() or settings.mi_did
        if is_placeholder(target_did):
            return {"ok": False, "error": "MI_DID 未配置"}
        url = f"{settings.xiaomusic_base_url}/playtts"
        status, data = await http_request_json(
            "GET",
            url,
            params={"did": target_did, "text": text},
            auth=self._auth(settings),
            timeout=8.0,
        )
        return {"ok": 200 <= status < 300, "status_code": status, "data": data}
