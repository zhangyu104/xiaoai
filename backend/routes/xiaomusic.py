"""XiaoMusic 集成路由：提供免下载网络电台歌单 JSON 与连接状态检测。"""

from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Request

from backend.services.xiaomusic import build_playlist_json

router = APIRouter(prefix="/api/xiaomusic", tags=["xiaomusic"])


@router.get("/playlist.json")
async def get_xiaomusic_playlist(request: Request) -> List[Dict[str, Any]]:
    settings = request.app.state.settings
    stations = request.app.state.stations
    return build_playlist_json(settings, stations)


@router.get("/status")
async def get_xiaomusic_status(request: Request) -> Dict[str, Any]:
    settings = request.app.state.settings
    xiaomusic_client = request.app.state.xiaomusic_client
    return await xiaomusic_client.get_status(settings)
