"""网络收音机控制与零落盘音频流中转路由。"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Body, HTTPException, Query, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

router = APIRouter(prefix="/api/radio", tags=["radio"])


class PlayRequest(BaseModel):
    station_id: Optional[str] = None


@router.get("/stations")
async def list_stations(request: Request) -> Dict[str, Any]:
    radio_manager = request.app.state.radio_manager
    return {"stations": radio_manager.list_stations()}


@router.get("/state")
async def get_radio_state(request: Request) -> Dict[str, Any]:
    settings = request.app.state.settings
    radio_manager = request.app.state.radio_manager
    return await radio_manager.get_state(settings)


@router.post("/play")
async def play_radio(
    request: Request,
    payload: Optional[PlayRequest] = Body(default=None),
) -> Dict[str, Any]:
    settings = request.app.state.settings
    radio_manager = request.app.state.radio_manager
    station_id = payload.station_id if payload else None
    try:
        return await radio_manager.play(settings, station_id=station_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/pause")
async def pause_radio(request: Request) -> Dict[str, Any]:
    settings = request.app.state.settings
    radio_manager = request.app.state.radio_manager
    return await radio_manager.pause(settings)


@router.post("/toggle")
async def toggle_radio(
    request: Request,
    payload: Optional[PlayRequest] = Body(default=None),
) -> Dict[str, Any]:
    settings = request.app.state.settings
    radio_manager = request.app.state.radio_manager
    station_id = payload.station_id if payload else None
    try:
        return await radio_manager.toggle(settings, station_id=station_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/probe/{station_id}")
async def probe_station(request: Request, station_id: str) -> Dict[str, Any]:
    radio_manager = request.app.state.radio_manager
    try:
        return await radio_manager.probe_station(station_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.head("/stream/{station_id}")
async def head_station_stream(
    request: Request,
    station_id: str,
    demo: bool = Query(default=False),
) -> Response:
    radio_manager = request.app.state.radio_manager
    station = radio_manager.get_station(station_id)
    if station is None:
        raise HTTPException(status_code=404, detail=f"Unknown station_id: {station_id}")

    media_type = "audio/wav" if demo else "audio/mpeg"
    return Response(
        status_code=200,
        media_type=media_type,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "Accept-Ranges": "none",
            "X-Station-Id": station.id,
        },
    )


@router.get("/stream/{station_id}")
async def stream_station(
    request: Request,
    station_id: str,
    demo: bool = Query(default=False, description="传 1 可强制使用内置零落盘试听音频流"),
) -> StreamingResponse:
    settings = request.app.state.settings
    radio_manager = request.app.state.radio_manager

    try:
        media_type, extra_headers, stream_iter = await radio_manager.open_station_stream(
            settings=settings,
            station_id=station_id,
            demo=demo,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    headers = {
        "Cache-Control": "no-store, no-cache, must-revalidate",
        "Pragma": "no-cache",
        "Accept-Ranges": "none",
        **extra_headers,
    }
    return StreamingResponse(stream_iter, media_type=media_type, headers=headers)
