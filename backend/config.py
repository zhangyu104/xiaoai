"""配置加载模块：支持 .env 文件与环境变量占位符校验。"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv_if_present(env_path: Path) -> None:
    """加载 .env 文件到 os.environ（不覆盖已存在的环境变量）。"""
    if not env_path.is_file():
        return
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv(dotenv_path=env_path, override=False)
        return
    except ImportError:
        pass

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and ((val[0] == val[-1] == '"') or (val[0] == val[-1] == "'")):
            val = val[1:-1]
        if key and key not in os.environ:
            os.environ[key] = val


def is_placeholder(value: str | None) -> bool:
    """判断配置值是否为空或示例占位符。"""
    if not value:
        return True
    v = value.strip()
    if not v:
        return True
    lower = v.lower()
    placeholder_prefixes = (
        "your_",
        "sk-your-",
        "change_me",
        "example_",
        "<",
    )
    if lower.startswith(placeholder_prefixes):
        return True
    if "your_server_ip" in lower or "your-api-key" in lower:
        return True
    return False


def _env_bool(name: str, default: bool = False) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def _env_int(name: str, default: int) -> int:
    val = os.getenv(name)
    if val is None or not val.strip():
        return default
    try:
        return int(val.strip())
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    val = os.getenv(name)
    if val is None or not val.strip():
        return default
    try:
        return float(val.strip())
    except ValueError:
        return default


@dataclass
class StationConfig:
    id: str
    name: str
    urls: List[str] = field(default_factory=list)
    description: str = ""
    format: str = "auto"
    demo_freq_hz: float = 440.0


@dataclass
class Settings:
    app_host: str
    app_port: int
    public_base_url: str
    app_timezone: str
    solar_term_display_mode: str

    weather_provider: str
    weather_city: str
    weather_lat: float
    weather_lon: float
    weather_api_key: str
    weather_qweather_host: str
    weather_qweather_location: str
    weather_amap_adcode: str
    weather_cache_ttl: int

    playback_mode: str
    radio_stations_file: str
    radio_transcode_bitrate: str
    radio_max_concurrent_streams: int
    radio_demo_fallback: bool

    xiaomusic_base_url: str
    xiaomusic_public_port: int
    xiaomusic_username: str
    xiaomusic_password: str
    mi_did: str
    mi_user: str
    xiaomusic_hostname: str

    deepseek_api_key: str
    deepseek_base_url: str
    deepseek_model: str
    deepseek_timeout: int
    deepseek_max_chars: int
    deepseek_tts_enabled: bool

    @classmethod
    def from_env(cls) -> "Settings":
        _load_dotenv_if_present(BASE_DIR / ".env")
        app_port = _env_int("APP_PORT", 8080)
        public_base = os.getenv("PUBLIC_BASE_URL", f"http://127.0.0.1:{app_port}").strip().rstrip("/")
        if not public_base:
            public_base = f"http://127.0.0.1:{app_port}"

        solar_mode = os.getenv("SOLAR_TERM_DISPLAY_MODE", "today_or_current").strip().lower()
        if solar_mode not in ("today_or_current", "today_only"):
            solar_mode = "today_or_current"

        playback_mode = os.getenv("PLAYBACK_MODE", "browser").strip().lower()
        if playback_mode not in ("browser", "xiaomusic", "auto"):
            playback_mode = "browser"

        return cls(
            app_host=os.getenv("APP_HOST", "0.0.0.0").strip(),
            app_port=app_port,
            public_base_url=public_base,
            app_timezone=os.getenv("APP_TIMEZONE", "Asia/Shanghai").strip() or "Asia/Shanghai",
            solar_term_display_mode=solar_mode,
            weather_provider=os.getenv("WEATHER_PROVIDER", "openmeteo").strip().lower() or "openmeteo",
            weather_city=os.getenv("WEATHER_CITY", "广州天河").strip() or "广州天河",
            weather_lat=_env_float("WEATHER_LAT", 23.1246),
            weather_lon=_env_float("WEATHER_LON", 113.3619),
            weather_api_key=os.getenv("WEATHER_API_KEY", "").strip(),
            weather_qweather_host=os.getenv("WEATHER_QWEATHER_HOST", "devapi.qweather.com").strip(),
            weather_qweather_location=os.getenv("WEATHER_QWEATHER_LOCATION", "101280109").strip(),
            weather_amap_adcode=os.getenv("WEATHER_AMAP_ADCODE", "440106").strip(),
            weather_cache_ttl=_env_int("WEATHER_CACHE_TTL", 1800),
            playback_mode=playback_mode,
            radio_stations_file=os.getenv("RADIO_STATIONS_FILE", "config/stations.json").strip(),
            radio_transcode_bitrate=os.getenv("RADIO_TRANSCODE_BITRATE", "96k").strip() or "96k",
            radio_max_concurrent_streams=max(1, _env_int("RADIO_MAX_CONCURRENT_STREAMS", 4)),
            radio_demo_fallback=_env_bool("RADIO_DEMO_FALLBACK", False),
            xiaomusic_base_url=os.getenv("XIAOMUSIC_BASE_URL", "http://xiaomusic:8090").strip().rstrip("/"),
            xiaomusic_public_port=_env_int("XIAOMUSIC_PUBLIC_PORT", 58090),
            xiaomusic_username=os.getenv("XIAOMUSIC_USERNAME", os.getenv("XIAOMUSIC_HTTPAUTH_USERNAME", "")).strip(),
            xiaomusic_password=os.getenv("XIAOMUSIC_PASSWORD", os.getenv("XIAOMUSIC_HTTPAUTH_PASSWORD", "")).strip(),
            mi_did=os.getenv("MI_DID", "").strip(),
            mi_user=os.getenv("MI_USER", "").strip(),
            xiaomusic_hostname=os.getenv("XIAOMUSIC_HOSTNAME", "").strip(),
            deepseek_api_key=os.getenv("DEEPSEEK_API_KEY", "").strip(),
            deepseek_base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1").strip().rstrip("/"),
            deepseek_model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat").strip() or "deepseek-chat",
            deepseek_timeout=max(3, _env_int("DEEPSEEK_TIMEOUT", 20)),
            deepseek_max_chars=max(20, _env_int("DEEPSEEK_MAX_CHARS", 120)),
            deepseek_tts_enabled=_env_bool("DEEPSEEK_TTS_ENABLED", True),
        )


def load_stations(settings: Settings) -> List[StationConfig]:
    """优先从 RADIO_STATIONS_FILE 加载电台配置，不存在时自动回落到 config/stations.example.json。"""
    candidate = Path(settings.radio_stations_file)
    if not candidate.is_absolute():
        candidate = BASE_DIR / candidate
    if not candidate.is_file():
        candidate = BASE_DIR / "config" / "stations.example.json"

    raw_list = json.loads(candidate.read_text(encoding="utf-8"))
    stations: List[StationConfig] = []
    for item in raw_list:
        stations.append(
            StationConfig(
                id=str(item["id"]).strip(),
                name=str(item["name"]).strip(),
                urls=[str(u).strip() for u in item.get("urls", []) if str(u).strip()],
                description=str(item.get("description", "")).strip(),
                format=str(item.get("format", "auto")).strip() or "auto",
                demo_freq_hz=float(item.get("demo_freq_hz", 440.0)),
            )
        )
    return stations
