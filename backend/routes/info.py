"""日历与天气综合信息接口（严格不含时间与风力字段）。"""

from __future__ import annotations

import datetime as dt
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Query, Request

from backend.services.lunar import build_calendar_info

router = APIRouter(prefix="/api", tags=["info"])


@router.get("/info")
async def get_info(
    request: Request,
    date: Optional[str] = Query(default=None, description="可选 YYYY-MM-DD 日期，用于测试校验"),
    refresh: bool = Query(default=False, description="是否强制刷新天气缓存"),
) -> Dict[str, Any]:
    settings = request.app.state.settings
    weather_service = request.app.state.weather_service

    parsed_date: Optional[dt.date] = None
    if date:
        try:
            parsed_date = dt.date.fromisoformat(date.strip())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"Invalid date format '{date}', expected YYYY-MM-DD") from exc

    calendar_data = build_calendar_info(
        target_date=parsed_date,
        timezone_name=settings.app_timezone,
        solar_term_display_mode=settings.solar_term_display_mode,
    )
    weather_data = await weather_service.get_weather(settings, force_refresh=refresh)

    return {
        "calendar": calendar_data,
        "weather": weather_data,
    }
