"""XiaoMusic 自定义插件：将语音指令转发到 xiaoai-web 的 DeepSeek 适老问答网关并播报回复。

使用方式（在 XiaoMusic 后台设置 -> user_key_word_dict 中配置）：
  "问问DeepSeek": "exec#ask_deepseek(\"请用简短通俗的话告诉我今天天气变化要注意什么\")"
"""

import json
import os
import urllib.error
import urllib.request

# XiaoMusic PluginManager 会在加载时注入 log 与 xiaomusic 实例
log = globals().get("log")
xiaomusic = globals().get("xiaomusic")


async def ask_deepseek(question: str, did: str = "") -> str:
    """调用 xiaoai-web /api/deepseek/ask，并通过 XiaoMusic do_tts 播报给老人听。"""
    base_url = os.getenv("XIAOAI_WEB_INTERNAL_URL", "http://xiaoai-web:8080").rstrip("/")
    endpoint = f"{base_url}/api/deepseek/ask"
    payload = json.dumps(
        {
            "question": str(question or "").strip(),
            "speak": False,
            "did": str(did or "").strip(),
        },
        ensure_ascii=False,
    ).encode("utf-8")

    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )

    answer = ""
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            answer = str(data.get("answer") or "").strip()
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        if log:
            log.warning(f"ask_deepseek request failed: {exc}")
        answer = "小爱现在网络有点忙，请稍后再试试。"

    target_did = did
    if not target_did and xiaomusic is not None:
        try:
            devices = getattr(xiaomusic.config, "mi_did", "") or ""
            target_did = devices.split(",")[0].strip()
        except Exception:
            target_did = ""

    if xiaomusic is not None and answer and target_did:
        try:
            await xiaomusic.do_tts(did=target_did, value=answer)
        except Exception as exc:
            if log:
                log.warning(f"ask_deepseek do_tts failed: {exc}")

    return answer
