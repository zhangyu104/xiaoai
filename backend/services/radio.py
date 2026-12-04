"""网络收音机状态机与零落盘流媒体中转服务。"""

from __future__ import annotations

import asyncio
import math
import shutil
import struct
from dataclasses import dataclass
from typing import Any, AsyncIterator, Dict, List, Optional, Tuple

from backend.config import Settings, StationConfig
from backend.http_client import http_probe, open_direct_audio_stream
from backend.services.xiaomusic import XiaoMusicClient


def _build_streaming_wav_header(sample_rate: int = 16000, channels: int = 1, bits_per_sample: int = 16) -> bytes:
    """构造适用于无限直播流的 WAV RIFF 头（数据长度设为 0x7FFFFFFF）。"""
    byte_rate = sample_rate * channels * bits_per_sample // 8
    block_align = channels * bits_per_sample // 8
    unknown_data_size = 0x7FFFF000
    riff_size = unknown_data_size + 36
    return struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        riff_size,
        b"WAVE",
        b"fmt ",
        16,
        1,  # PCM
        channels,
        sample_rate,
        byte_rate,
        block_align,
        bits_per_sample,
        b"data",
        unknown_data_size,
    )


async def generate_demo_wav_stream(freq_hz: float = 440.0) -> AsyncIterator[bytes]:
    """生成无落盘、温和舒缓的双和弦演示 WAV 音频流（用于无网络/无设备云端调试与测试）。"""
    sample_rate = 16000
    chunk_samples = 1600  # 每块 100ms
    yield _build_streaming_wav_header(sample_rate=sample_rate)

    phase_step_1 = 2.0 * math.pi * freq_hz / sample_rate
    phase_step_2 = 2.0 * math.pi * (freq_hz * 1.25) / sample_rate
    sample_index = 0

    while True:
        buf = bytearray(chunk_samples * 2)
        for i in range(chunk_samples):
            t = sample_index + i
            # 轻柔的呼吸感音量包络，避免刺耳蜂鸣
            envelope = 0.25 + 0.10 * math.sin(2.0 * math.pi * t / (sample_rate * 2.0))
            val = (
                math.sin(phase_step_1 * t) * 0.65
                + math.sin(phase_step_2 * t) * 0.35
            ) * envelope
            pcm = max(-32767, min(32767, int(val * 10000)))
            struct.pack_into("<h", buf, i * 2, pcm)
        sample_index += chunk_samples
        yield bytes(buf)
        await asyncio.sleep(0.05)


@dataclass
class RadioState:
    status: str = "stopped"  # stopped | playing | paused
    station_id: Optional[str] = None
    last_station_id: str = "zgzs"
    playback_mode: str = "browser"
    xiaomusic_dispatched: bool = False
    message: str = ""


class RadioManager:
    def __init__(self, stations: List[StationConfig], max_concurrent_streams: int = 4) -> None:
        self._stations = stations
        self._station_map: Dict[str, StationConfig] = {s.id: s for s in stations}
        default_id = stations[0].id if stations else "zgzs"
        self._state = RadioState(last_station_id=default_id)
        self._lock = asyncio.Lock()
        self._stream_semaphore = asyncio.Semaphore(max(1, max_concurrent_streams))
        self._xiaomusic = XiaoMusicClient()

    def list_stations(self) -> List[Dict[str, Any]]:
        return [
            {
                "id": s.id,
                "name": s.name,
                "description": s.description,
                "stream_path": f"/api/radio/stream/{s.id}",
                "urls_count": len(s.urls),
            }
            for s in self._stations
        ]

    def get_station(self, station_id: str) -> Optional[StationConfig]:
        return self._station_map.get(station_id)

    def _serialize_state(self, settings: Settings) -> Dict[str, Any]:
        active_station = self._station_map.get(self._state.station_id or "")
        last_station = self._station_map.get(self._state.last_station_id)
        stream_station_id = self._state.station_id or self._state.last_station_id
        return {
            "status": self._state.status,
            "is_playing": self._state.status == "playing",
            "station_id": self._state.station_id,
            "station_name": active_station.name if active_station else None,
            "last_station_id": self._state.last_station_id,
            "last_station_name": last_station.name if last_station else None,
            "playback_mode": self._state.playback_mode,
            "configured_playback_mode": settings.playback_mode,
            "xiaomusic_dispatched": self._state.xiaomusic_dispatched,
            "stream_url": f"/api/radio/stream/{stream_station_id}",
            "message": self._state.message,
        }

    async def _resolve_target_mode(self, settings: Settings) -> str:
        if settings.playback_mode == "browser":
            return "browser"
        if settings.playback_mode == "xiaomusic":
            return "xiaomusic"
        # auto: XiaoMusic 已配置且可达时走 xiaomusic，否则平滑回落 browser
        if self._xiaomusic.is_configured(settings):
            ver = await self._xiaomusic.get_version(settings)
            if ver.get("reachable"):
                return "xiaomusic"
        return "browser"

    async def get_state(self, settings: Settings) -> Dict[str, Any]:
        async with self._lock:
            return self._serialize_state(settings)

    async def play(self, settings: Settings, station_id: Optional[str] = None) -> Dict[str, Any]:
        async with self._lock:
            target_id = (station_id or "").strip() or self._state.last_station_id
            station = self._station_map.get(target_id)
            if station is None:
                raise KeyError(f"Unknown station_id: {target_id}")

            mode = await self._resolve_target_mode(settings)
            dispatched = False
            msg = ""

            if mode == "xiaomusic":
                relay_url = f"{settings.public_base_url.rstrip('/')}/api/radio/stream/{station.id}"
                res = await self._xiaomusic.play_url(settings, relay_url)
                dispatched = bool(res.get("ok"))
                if not dispatched:
                    msg = f"XiaoMusic 下发未就绪（{res.get('error', '请检查配置')}），前端可继续本地试听"
                    mode = "browser"
                else:
                    msg = f"已推送至 LX04 播放：{station.name}"

            self._state.status = "playing"
            self._state.station_id = station.id
            self._state.last_station_id = station.id
            self._state.playback_mode = mode
            self._state.xiaomusic_dispatched = dispatched
            self._state.message = msg
            return self._serialize_state(settings)

    async def pause(self, settings: Settings) -> Dict[str, Any]:
        async with self._lock:
            mode = self._state.playback_mode
            dispatched = False
            msg = "已暂停播放"

            if mode == "xiaomusic" or settings.playback_mode == "xiaomusic":
                if self._xiaomusic.is_configured(settings):
                    res = await self._xiaomusic.stop_device(settings)
                    dispatched = bool(res.get("ok"))
                    if dispatched:
                        msg = "已通知 LX04 停止播放"

            if self._state.station_id:
                self._state.last_station_id = self._state.station_id
            self._state.status = "paused"
            self._state.station_id = None
            self._state.xiaomusic_dispatched = dispatched
            self._state.message = msg
            return self._serialize_state(settings)

    async def toggle(self, settings: Settings, station_id: Optional[str] = None) -> Dict[str, Any]:
        async with self._lock:
            currently_playing = self._state.status == "playing"
        if currently_playing:
            return await self.pause(settings)
        return await self.play(settings, station_id=station_id)

    async def probe_station(self, station_id: str) -> Dict[str, Any]:
        station = self._station_map.get(station_id)
        if station is None:
            raise KeyError(f"Unknown station_id: {station_id}")
        checks = await asyncio.gather(*(http_probe(u) for u in station.urls))
        return {
            "station_id": station.id,
            "station_name": station.name,
            "ffmpeg_available": shutil.which("ffmpeg") is not None,
            "any_reachable": any(c["ok"] for c in checks),
            "sources": checks,
        }

    async def open_station_stream(
        self,
        settings: Settings,
        station_id: str,
        demo: bool = False,
    ) -> Tuple[str, Dict[str, str], AsyncIterator[bytes]]:
        """打开电台流中转（纯内存管道，绝不下载写盘，客户端断开即自动清理子进程）。"""
        station = self._station_map.get(station_id)
        if station is None:
            raise KeyError(f"Unknown station_id: {station_id}")

        await self._stream_semaphore.acquire()
        released = False

        def _release() -> None:
            nonlocal released
            if not released:
                released = True
                self._stream_semaphore.release()

        if demo:
            raw_gen = generate_demo_wav_stream(station.demo_freq_hz)

            async def _guarded_demo() -> AsyncIterator[bytes]:
                try:
                    async for chunk in raw_gen:
                        yield chunk
                finally:
                    _release()

            return (
                "audio/wav",
                {"X-Stream-Mode": "demo", "X-Station-Id": station.id},
                _guarded_demo(),
            )

        ffmpeg_bin = shutil.which("ffmpeg")
        errors: List[str] = []

        for url in station.urls:
            is_hls = ".m3u8" in url.lower() or station.format == "hls"
            if is_hls:
                if not ffmpeg_bin:
                    errors.append(f"{url}: ffmpeg not installed for HLS")
                    continue
                try:
                    stream = await self._open_ffmpeg_hls_pipe(
                        ffmpeg_bin,
                        url,
                        settings.radio_transcode_bitrate,
                    )

                    async def _guarded_hls() -> AsyncIterator[bytes]:
                        try:
                            async for chunk in stream:
                                yield chunk
                        finally:
                            _release()

                    return (
                        "audio/mpeg",
                        {
                            "X-Stream-Mode": "hls-transcode",
                            "X-Station-Id": station.id,
                            "X-Upstream-Source": url,
                        },
                        _guarded_hls(),
                    )
                except Exception as exc:
                    errors.append(f"{url}: {exc}")
                    continue
            else:
                try:
                    ctype, raw_stream = await open_direct_audio_stream(url)

                    async def _guarded_direct() -> AsyncIterator[bytes]:
                        try:
                            async for chunk in raw_stream:
                                yield chunk
                        finally:
                            _release()

                    return (
                        ctype or "audio/mpeg",
                        {
                            "X-Stream-Mode": "direct-proxy",
                            "X-Station-Id": station.id,
                            "X-Upstream-Source": url,
                        },
                        _guarded_direct(),
                    )
                except Exception as exc:
                    errors.append(f"{url}: {exc}")
                    continue

        if settings.radio_demo_fallback:
            raw_gen = generate_demo_wav_stream(station.demo_freq_hz)

            async def _guarded_fallback() -> AsyncIterator[bytes]:
                try:
                    async for chunk in raw_gen:
                        yield chunk
                finally:
                    _release()

            return (
                "audio/wav",
                {
                    "X-Stream-Mode": "demo-fallback",
                    "X-Station-Id": station.id,
                    "X-Upstream-Errors": "; ".join(errors)[:300],
                },
                _guarded_fallback(),
            )

        _release()
        raise RuntimeError(
            f"All upstream sources unavailable for station '{station.id}': {'; '.join(errors)}"
        )

    async def _open_ffmpeg_hls_pipe(
        self,
        ffmpeg_bin: str,
        hls_url: str,
        bitrate: str,
    ) -> AsyncIterator[bytes]:
        """使用 ffmpeg 将 m3u8 实时转码为单声道/立体声低内存 MP3 管道输出。"""
        proc = await asyncio.create_subprocess_exec(
            ffmpeg_bin,
            "-hide_banner",
            "-loglevel",
            "error",
            "-reconnect",
            "1",
            "-reconnect_streamed",
            "1",
            "-reconnect_delay_max",
            "5",
            "-i",
            hls_url,
            "-vn",
            "-c:a",
            "libmp3lame",
            "-b:a",
            bitrate,
            "-f",
            "mp3",
            "pipe:1",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        assert proc.stdout is not None
        try:
            first_chunk = await asyncio.wait_for(proc.stdout.read(8192), timeout=12.0)
        except Exception:
            await self._terminate_proc(proc)
            raise

        if not first_chunk:
            err_text = ""
            if proc.stderr:
                err_bytes = await proc.stderr.read()
                err_text = err_bytes.decode("utf-8", errors="ignore").strip()
            await self._terminate_proc(proc)
            raise RuntimeError(err_text or "ffmpeg produced empty output")

        async def _iter_ffmpeg() -> AsyncIterator[bytes]:
            try:
                yield first_chunk
                while True:
                    chunk = await proc.stdout.read(16384)  # type: ignore[union-attr]
                    if not chunk:
                        break
                    yield chunk
            finally:
                await self._terminate_proc(proc)

        return _iter_ffmpeg()

    @staticmethod
    async def _terminate_proc(proc: asyncio.subprocess.Process) -> None:
        if proc.returncode is not None:
            return
        try:
            proc.terminate()
            await asyncio.wait_for(proc.wait(), timeout=2.0)
        except Exception:
            try:
                proc.kill()
                await proc.wait()
            except Exception:
                pass
