"""天气服务模块：支持 Open-Meteo / 和风天气 / 高德天气 / Mock，严格剔除所有风力与风向字段。"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from backend.config import Settings, is_placeholder
from backend.http_client import http_request_json


@dataclass
class WeatherCacheEntry:
    expires_at: float
    payload: Dict[str, object]


def _map_wmo_code(code: int) -> Tuple[str, str]:
    """将 WMO 天气编码映射为中文描述与标准图标键（绝不包含风力）。"""
    if code == 0:
        return "晴", "sunny"
    if code in (1, 2):
        return "多云", "partly_cloudy"
    if code == 3:
        return "阴", "cloudy"
    if code in (45, 48):
        return "雾", "fog"
    if code in (51, 53, 55, 56, 57, 61, 63, 80, 81):
        return "小雨", "rain"
    if code in (65, 66, 67, 82):
        return "大雨", "heavy_rain"
    if code in (71, 73, 75, 77, 85, 86):
        return "雪", "snow"
    if code in (95, 96, 99):
        return "雷阵雨", "thunder"
    return "多云", "partly_cloudy"


def _map_chinese_condition_to_icon(text: str) -> str:
    if not text:
        return "sunny"
    if "雷" in text:
        return "thunder"
    if "雪" in text or "冰雹" in text:
        return "snow"
    if "暴雨" in text or "大雨" in text:
        return "heavy_rain"
    if "雨" in text:
        return "rain"
    if "雾" in text or "霾" in text or "沙" in text:
        return "fog"
    if "阴" in text:
        return "cloudy"
    if "多云" in text:
        return "partly_cloudy"
    if "晴" in text:
        return "sunny"
    return "partly_cloudy"


def _format_weather_payload(
    city: str,
    condition: str,
    icon: str,
    temp_low: int,
    temp_high: int,
    provider: str,
    degraded: bool = False,
) -> Dict[str, object]:
    """统一输出格式，严格保证只含天气与温度范围，绝无风力/风向/时间字段。"""
    low_val = min(temp_low, temp_high)
    high_val = max(temp_low, temp_high)
    return {
        "city": city,
        "condition": condition,
        "icon": icon,
        "temp_low": low_val,
        "temp_high": high_val,
        "display_text": f"{condition} {low_val}°~{high_val}°",
        "provider": provider,
        "degraded": degraded,
    }


class WeatherService:
    def __init__(self) -> None:
        self._cache: Dict[str, WeatherCacheEntry] = {}

    async def get_weather(self, settings: Settings, force_refresh: bool = False) -> Dict[str, object]:
        provider = settings.weather_provider
        cache_key = (
            f"{provider}:{settings.weather_city}:{settings.weather_lat}:{settings.weather_lon}:"
            f"{settings.weather_qweather_location}:{settings.weather_amap_adcode}"
        )
        now = time.monotonic()

        if not force_refresh and cache_key in self._cache:
            entry = self._cache[cache_key]
            if entry.expires_at > now:
                return dict(entry.payload)

        payload: Optional[Dict[str, object]] = None
        if provider == "mock":
            payload = _format_weather_payload(
                city=settings.weather_city,
                condition="晴",
                icon="sunny",
                temp_low=16,
                temp_high=23,
                provider="mock",
                degraded=False,
            )
        elif provider == "qweather":
            payload = await self._fetch_qweather(settings)
        elif provider == "amap":
            payload = await self._fetch_amap(settings)
        else:
            payload = await self._fetch_openmeteo(settings)

        if payload is None:
            # 异常/断网时优雅降级，确保适老屏始终有清晰的天气展示，绝不崩溃
            payload = _format_weather_payload(
                city=settings.weather_city,
                condition="晴",
                icon="sunny",
                temp_low=16,
                temp_high=23,
                provider="fallback",
                degraded=True,
            )
            ttl = min(120, max(30, settings.weather_cache_ttl))
        else:
            ttl = max(60, settings.weather_cache_ttl)

        self._cache[cache_key] = WeatherCacheEntry(expires_at=now + ttl, payload=payload)
        return dict(payload)

    async def _fetch_openmeteo(self, settings: Settings) -> Optional[Dict[str, object]]:
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": settings.weather_lat,
            "longitude": settings.weather_lon,
            "daily": "weather_code,temperature_2m_max,temperature_2m_min",
            "timezone": settings.app_timezone,
            "forecast_days": 1,
        }
        try:
            status, data = await http_request_json("GET", url, params=params, timeout=6.0)
            if status != 200 or not isinstance(data, dict):
                return None
            daily = data.get("daily") or {}
            codes = daily.get("weather_code") or []
            t_min = daily.get("temperature_2m_min") or []
            t_max = daily.get("temperature_2m_max") or []
            if not codes or not t_min or not t_max:
                return None
            condition, icon = _map_wmo_code(int(codes[0]))
            return _format_weather_payload(
                city=settings.weather_city,
                condition=condition,
                icon=icon,
                temp_low=int(round(float(t_min[0]))),
                temp_high=int(round(float(t_max[0]))),
                provider="openmeteo",
                degraded=False,
            )
        except Exception:
            return None

    async def _fetch_qweather(self, settings: Settings) -> Optional[Dict[str, object]]:
        if is_placeholder(settings.weather_api_key):
            return None
        host = settings.weather_qweather_host.strip().rstrip("/")
        url = f"https://{host}/v7/weather/3d"
        params = {
            "location": settings.weather_qweather_location,
            "key": settings.weather_api_key,
            "lang": "zh",
        }
        try:
            status, data = await http_request_json("GET", url, params=params, timeout=6.0)
            if status != 200 or not isinstance(data, dict) or data.get("code") != "200":
                return None
            daily = data.get("daily") or []
            if not daily:
                return None
            today = daily[0]
            condition = str(today.get("textDay") or "晴").strip()
            icon = _map_chinese_condition_to_icon(condition)
            return _format_weather_payload(
                city=settings.weather_city,
                condition=condition,
                icon=icon,
                temp_low=int(round(float(today["tempMin"]))),
                temp_high=int(round(float(today["tempMax"]))),
                provider="qweather",
                degraded=False,
            )
        except Exception:
            return None

    async def _fetch_amap(self, settings: Settings) -> Optional[Dict[str, object]]:
        if is_placeholder(settings.weather_api_key):
            return None
        url = "https://restapi.amap.com/v3/weather/weatherInfo"
        params = {
            "city": settings.weather_amap_adcode,
            "key": settings.weather_api_key,
            "extensions": "all",
        }
        try:
            status, data = await http_request_json("GET", url, params=params, timeout=6.0)
            if status != 200 or not isinstance(data, dict) or data.get("status") != "1":
                return None
            forecasts = data.get("forecasts") or []
            if not forecasts:
                return None
            casts = forecasts[0].get("casts") or []
            if not casts:
                return None
            today = casts[0]
            condition = str(today.get("dayweather") or "晴").strip()
            icon = _map_chinese_condition_to_icon(condition)
            return _format_weather_payload(
                city=settings.weather_city,
                condition=condition,
                icon=icon,
                temp_low=int(round(float(today["nighttemp"]))),
                temp_high=int(round(float(today["daytemp"]))),
                provider="amap",
                degraded=False,
            )
        except Exception:
            return None
