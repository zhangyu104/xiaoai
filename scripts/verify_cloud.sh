#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-http://127.0.0.1:8080}"
BASE_URL="${BASE_URL%/}"

echo "============================================================"
echo "验证云端服务: ${BASE_URL}"
echo "============================================================"

pass() { echo "[PASS] $1"; }
fail() { echo "[FAIL] $1"; exit 1; }

# 1. /api/health
HEALTH_JSON="$(curl -fsS "${BASE_URL}/api/health")" || fail "/api/health 请求失败"
echo "  /api/health -> ${HEALTH_JSON}"
python3 - <<PY
import json, sys
data = json.loads("""${HEALTH_JSON}""")
assert data.get("status") == "ok", data
PY
pass "/api/health 返回正常"

# 2. /api/info（校验公历、农历节气、天气，且严禁出现时间或风力）
INFO_JSON="$(curl -fsS "${BASE_URL}/api/info?date=2026-12-03")" || fail "/api/info 请求失败"
echo "  /api/info?date=2026-12-03 -> ${INFO_JSON}"
python3 - <<PY
import json, re
data = json.loads('''${INFO_JSON}''')
cal = data["calendar"]
weather = data["weather"]
assert cal["gregorian_text"] == "12月3日 星期四", cal
assert cal["lunar_text"].startswith("十月廿五"), cal
assert "display_text" in weather and weather["display_text"], weather
raw = json.dumps(data, ensure_ascii=False)
assert "风" not in raw and "wind" not in raw.lower(), f"发现禁用风力字段: {raw}"
assert re.search(r"\b\d{1,2}:\d{2}\b", raw) is None, f"发现禁用时间字段: {raw}"
PY
pass "/api/info 结构正确且严格不含时间与风力"

# 3. /api/radio/stations & play & pause
STATIONS_JSON="$(curl -fsS "${BASE_URL}/api/radio/stations")" || fail "/api/radio/stations 失败"
echo "  /api/radio/stations -> ${STATIONS_JSON}"
PLAY_JSON="$(curl -fsS -X POST "${BASE_URL}/api/radio/play" -H "Content-Type: application/json" -d '{"station_id":"zgzs"}')" || fail "POST /api/radio/play 失败"
python3 - <<PY
import json
d = json.loads('''${PLAY_JSON}''')
assert d["is_playing"] is True and d["station_id"] == "zgzs", d
PY
PAUSE_JSON="$(curl -fsS -X POST "${BASE_URL}/api/radio/pause")" || fail "POST /api/radio/pause 失败"
python3 - <<PY
import json
d = json.loads('''${PAUSE_JSON}''')
assert d["is_playing"] is False, d
PY
pass "收音机播放/暂停状态机接口正常"

# 4. 电台音频流输出验证（优先测试实时源，若云环境隔离或不可达则使用 ?demo=1 验证链路）
TMP_AUDIO="$(mktemp)"
trap 'rm -f "${TMP_AUDIO}"' EXIT

if curl -fsS --max-time 6 "${BASE_URL}/api/radio/stream/zgzs" --output "${TMP_AUDIO}" 2>/dev/null || [[ -s "${TMP_AUDIO}" ]]; then
  BYTES="$(wc -c < "${TMP_AUDIO}")"
  if [[ "${BYTES}" -gt 512 ]]; then
    pass "实时电台流 /api/radio/stream/zgzs 已输出 ${BYTES} 字节"
  else
    curl -fsS --max-time 3 "${BASE_URL}/api/radio/stream/zgzs?demo=1" --output "${TMP_AUDIO}" 2>/dev/null || true
    BYTES="$(wc -c < "${TMP_AUDIO}")"
    [[ "${BYTES}" -gt 1024 ]] || fail "演示流输出字节不足 (${BYTES})"
    pass "演示音频流 /api/radio/stream/zgzs?demo=1 已输出 ${BYTES} 字节"
  fi
else
  curl -fsS --max-time 3 "${BASE_URL}/api/radio/stream/zgzs?demo=1" --output "${TMP_AUDIO}" 2>/dev/null || true
  BYTES="$(wc -c < "${TMP_AUDIO}")"
  [[ "${BYTES}" -gt 1024 ]] || fail "音频流接口输出不足 (${BYTES})"
  pass "演示音频流 /api/radio/stream/zgzs?demo=1 已输出 ${BYTES} 字节"
fi

# 5. XiaoMusic 歌单与状态接口
XM_PLAYLIST="$(curl -fsS "${BASE_URL}/api/xiaomusic/playlist.json")" || fail "/api/xiaomusic/playlist.json 失败"
python3 - <<PY
import json
d = json.loads('''${XM_PLAYLIST}''')
assert isinstance(d, list) and len(d) >= 1 and len(d[0]["musics"]) == 2, d
assert all(m["type"] == "radio" for m in d[0]["musics"]), d
PY
curl -fsS "${BASE_URL}/api/xiaomusic/status" >/dev/null || fail "/api/xiaomusic/status 失败"
pass "XiaoMusic 歌单与状态接口正常"

# 6. DeepSeek 网关与状态接口
curl -fsS "${BASE_URL}/api/deepseek/status" >/dev/null || fail "/api/deepseek/status 失败"
DS_MOCK="$(curl -fsS -X POST "${BASE_URL}/api/deepseek/ask" -H "Content-Type: application/json" -d '{"question":"天冷要注意什么","mock":true}')" || fail "/api/deepseek/ask 失败"
python3 - <<PY
import json
d = json.loads('''${DS_MOCK}''')
assert d["ok"] is True and d["answer"], d
PY
pass "DeepSeek 问答网关接口正常"

# 7. 前端页面验证
HTML_CONTENT="$(curl -fsS "${BASE_URL}/")" || fail "GET / 前端页面失败"
python3 - <<PY
html = '''${HTML_CONTENT}'''
for kw in ("中国之声", "潮州戏曲", "播放"):
    assert kw in html, f"缺少关键文案: {kw}"
for forbidden in ("风力", "风向", "风速"):
    assert forbidden not in html, f"页面包含禁用文案: {forbidden}"
PY
pass "前端页面 (GET /) 渲染内容校验通过"

echo "============================================================"
echo "全部云端接口与页面校验通过！"
echo "============================================================"
