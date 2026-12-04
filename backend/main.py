"""FastAPI 主入口：挂载全部 API、静态前端页面与健康检查端点。"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Dict

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.config import BASE_DIR, Settings, is_placeholder, load_stations
from backend.routes.deepseek import router as deepseek_router
from backend.routes.info import router as info_router
from backend.routes.radio import router as radio_router
from backend.routes.xiaomusic import router as xiaomusic_router
from backend.services.deepseek import DeepSeekService
from backend.services.radio import RadioManager
from backend.services.weather import WeatherService
from backend.services.xiaomusic import XiaoMusicClient

FRONTEND_DIR = BASE_DIR / "frontend"


def create_app(settings_override: Settings | None = None) -> FastAPI:
    settings = settings_override or Settings.from_env()
    stations = load_stations(settings)

    app = FastAPI(
        title="LX04 适老化日历与网络收音机系统",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url=None,
    )

    app.state.settings = settings
    app.state.stations = stations
    app.state.weather_service = WeatherService()
    app.state.radio_manager = RadioManager(
        stations=stations,
        max_concurrent_streams=settings.radio_max_concurrent_streams,
    )
    app.state.xiaomusic_client = XiaoMusicClient()
    app.state.deepseek_service = DeepSeekService()

    @app.middleware("http")
    async def no_cache_for_api_and_html(request: Request, call_next):
        response = await call_next(request)
        if request.url.path == "/" or request.url.path.startswith("/api/"):
            if "Cache-Control" not in response.headers:
                response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        return response

    @app.get("/api/health")
    async def health(request: Request) -> Dict[str, Any]:
        cfg: Settings = request.app.state.settings
        return {
            "status": "ok",
            "service": "lx04-elderly-calendar-radio",
            "playback_mode": cfg.playback_mode,
            "weather_provider": cfg.weather_provider,
            "ffmpeg_available": shutil.which("ffmpeg") is not None,
            "xiaomusic_configured": not is_placeholder(cfg.mi_did),
            "deepseek_configured": not is_placeholder(cfg.deepseek_api_key),
            "stations_count": len(request.app.state.stations),
        }

    app.include_router(info_router)
    app.include_router(radio_router)
    app.include_router(xiaomusic_router)
    app.include_router(deepseek_router)

    if FRONTEND_DIR.is_dir():
        app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/")
    async def serve_index():
        index_file = FRONTEND_DIR / "index.html"
        if not index_file.is_file():
            return JSONResponse({"detail": "frontend/index.html not found"}, status_code=404)
        return FileResponse(
            path=str(index_file),
            media_type="text/html; charset=utf-8",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )

    return app


app = create_app()
