import json
import re
import socket
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request

import uvicorn

from backend.config import Settings
from backend.main import create_app


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class ApiIntegrationTests(unittest.TestCase):
    server: uvicorn.Server
    thread: threading.Thread
    base_url: str

    @classmethod
    def setUpClass(cls) -> None:
        port = _find_free_port()
        settings = Settings.from_env()
        settings.app_host = "127.0.0.1"
        settings.app_port = port
        settings.public_base_url = f"http://127.0.0.1:{port}"
        settings.weather_provider = "mock"
        settings.playback_mode = "browser"
        settings.radio_demo_fallback = True
        settings.deepseek_api_key = "sk-your-deepseek-api-key"
        settings.mi_did = "your_lx04_device_id"

        app = create_app(settings_override=settings)
        config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
        cls.server = uvicorn.Server(config)
        cls.thread = threading.Thread(target=cls.server.run, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{port}"

        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(f"{cls.base_url}/api/health", timeout=1.0) as resp:
                    if resp.status == 200:
                        return
            except Exception:
                time.sleep(0.1)
        raise RuntimeError("Test server failed to start in time")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.should_exit = True
        cls.thread.join(timeout=5.0)

    def _request_json(self, path: str, method: str = "GET", body=None):
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))

    def test_health(self) -> None:
        status, data = self._request_json("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["stations_count"], 2)

    def test_info_excludes_time_and_wind(self) -> None:
        status, data = self._request_json("/api/info?date=2026-12-03")
        self.assertEqual(status, 200)
        self.assertEqual(data["calendar"]["gregorian_text"], "12月3日 星期四")
        self.assertEqual(data["calendar"]["lunar_text"], "十月廿五 小雪")
        self.assertEqual(data["weather"]["display_text"], "晴 16°~23°")

        status2, data2 = self._request_json("/api/info?date=2026-12-07")
        self.assertEqual(status2, 200)
        self.assertEqual(data2["calendar"]["lunar_text"], "十月廿九 大雪")

        raw = json.dumps(data, ensure_ascii=False)
        self.assertNotIn("风", raw)
        self.assertNotIn("wind", raw.lower())
        self.assertIsNone(re.search(r"\b\d{1,2}:\d{2}\b", raw))

    def test_radio_state_and_controls(self) -> None:
        _, stations_data = self._request_json("/api/radio/stations")
        ids = [s["id"] for s in stations_data["stations"]]
        self.assertEqual(ids, ["zgzs", "czxq"])

        _, st0 = self._request_json("/api/radio/state")
        self.assertFalse(st0["is_playing"])

        _, st1 = self._request_json("/api/radio/play", method="POST", body={"station_id": "zgzs"})
        self.assertTrue(st1["is_playing"])
        self.assertEqual(st1["station_id"], "zgzs")

        _, st2 = self._request_json("/api/radio/play", method="POST", body={"station_id": "czxq"})
        self.assertTrue(st2["is_playing"])
        self.assertEqual(st2["station_id"], "czxq")

        _, st3 = self._request_json("/api/radio/pause", method="POST")
        self.assertFalse(st3["is_playing"])
        self.assertIsNone(st3["station_id"])
        self.assertEqual(st3["last_station_id"], "czxq")

        _, st4 = self._request_json("/api/radio/toggle", method="POST")
        self.assertTrue(st4["is_playing"])
        self.assertEqual(st4["station_id"], "czxq")

        _, st5 = self._request_json("/api/radio/toggle", method="POST")
        self.assertFalse(st5["is_playing"])

    def test_radio_stream_head_and_audio_bytes(self) -> None:
        for sid in ("zgzs", "czxq"):
            head_req = urllib.request.Request(f"{self.base_url}/api/radio/stream/{sid}?demo=1", method="HEAD")
            with urllib.request.urlopen(head_req, timeout=5.0) as head_resp:
                self.assertEqual(head_resp.status, 200)
                self.assertIn("audio/", head_resp.headers.get("Content-Type", ""))

            with urllib.request.urlopen(f"{self.base_url}/api/radio/stream/{sid}?demo=1", timeout=5.0) as stream_resp:
                self.assertEqual(stream_resp.status, 200)
                self.assertEqual(stream_resp.headers.get("Content-Type"), "audio/wav")
                chunk = stream_resp.read(8192)
                self.assertEqual(len(chunk), 8192)
                self.assertTrue(chunk.startswith(b"RIFF"))
                self.assertEqual(chunk[8:12], b"WAVE")

    def test_xiaomusic_playlist_and_status(self) -> None:
        status, playlist = self._request_json("/api/xiaomusic/playlist.json")
        self.assertEqual(status, 200)
        self.assertEqual(len(playlist), 1)
        musics = playlist[0]["musics"]
        self.assertEqual(len(musics), 2)
        self.assertEqual(musics[0]["name"], "中国之声")
        self.assertEqual(musics[0]["type"], "radio")
        self.assertEqual(musics[0]["url"], f"{self.base_url}/api/radio/stream/zgzs")

        st_code, xm_status = self._request_json("/api/xiaomusic/status")
        self.assertEqual(st_code, 200)
        self.assertFalse(xm_status["configured"])

    def test_deepseek_status_unconfigured_and_mock(self) -> None:
        _, st = self._request_json("/api/deepseek/status")
        self.assertFalse(st["configured"])

        _, unconf = self._request_json(
            "/api/deepseek/ask",
            method="POST",
            body={"question": "明天适合散步吗"},
        )
        self.assertFalse(unconf["ok"])
        self.assertEqual(unconf["mode"], "unconfigured")

        _, mocked = self._request_json(
            "/api/deepseek/ask",
            method="POST",
            body={"question": "天冷了要注意什么", "mock": True},
        )
        self.assertTrue(mocked["ok"])
        self.assertEqual(mocked["mode"], "mock")
        self.assertNotIn("*", mocked["answer"])
        self.assertNotIn("#", mocked["answer"])

        q = urllib.parse.quote("吃什么好")
        _, hook = self._request_json(f"/api/deepseek/hook?q={q}&mock=1")
        self.assertTrue(hook["ok"])
        self.assertEqual(hook["mode"], "mock")

    def test_frontend_html_constraints(self) -> None:
        with urllib.request.urlopen(f"{self.base_url}/", timeout=5.0) as resp:
            self.assertEqual(resp.status, 200)
            html = resp.read().decode("utf-8")
        self.assertIn("中国之声", html)
        self.assertIn("潮州戏曲", html)
        self.assertIn("播放", html)
        self.assertNotIn("风力", html)
        self.assertNotIn("风向", html)
        self.assertNotIn("风速", html)


if __name__ == "__main__":
    unittest.main()
