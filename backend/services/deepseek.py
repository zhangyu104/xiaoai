"""DeepSeek 适老语音问答服务：精简口语化纯文本回答，适配小爱音箱 TTS 播报。"""

from __future__ import annotations

import re
from typing import Any, Dict

from backend.config import Settings, is_placeholder
from backend.http_client import http_request_json
from backend.services.xiaomusic import XiaoMusicClient


def clean_for_tts(text: str, max_chars: int = 120) -> str:
    """清理 Markdown、项目符号与多余空白，转为适合语音直接播报的温和口语纯文本。"""
    cleaned = text or ""
    cleaned = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", cleaned)
    cleaned = re.sub(r"```[\s\S]*?```", " ", cleaned)
    cleaned = re.sub(r"[`*_#>~|]+", "", cleaned)
    cleaned = re.sub(r"(?m)^\s*[-•\d]+[\.、]\s*", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if max_chars > 0 and len(cleaned) > max_chars:
        trimmed = cleaned[:max_chars]
        for sep in ("。", "！", "？", "；", "，"):
            pos = trimmed.rfind(sep)
            if pos >= max_chars // 2:
                return trimmed[: pos + 1]
        return trimmed.rstrip("，、 ") + "。"
    return cleaned


class DeepSeekService:
    def __init__(self) -> None:
        self._xiaomusic = XiaoMusicClient()

    def get_status(self, settings: Settings) -> Dict[str, Any]:
        configured = not is_placeholder(settings.deepseek_api_key)
        return {
            "configured": configured,
            "base_url": settings.deepseek_base_url,
            "model": settings.deepseek_model,
            "max_chars": settings.deepseek_max_chars,
            "tts_enabled": settings.deepseek_tts_enabled,
        }

    async def ask(
        self,
        settings: Settings,
        question: str,
        speak: bool = False,
        did: str = "",
        mock: bool = False,
    ) -> Dict[str, Any]:
        q = (question or "").strip()
        if not q:
            return {
                "ok": False,
                "configured": not is_placeholder(settings.deepseek_api_key),
                "mode": "invalid",
                "question": "",
                "answer": "请问您想了解什么呢？可以再说一次。",
                "tts_dispatched": False,
            }

        configured = not is_placeholder(settings.deepseek_api_key)
        if mock:
            raw_answer = f"您好，关于“{q}”，建议保持心情舒畅、注意保暖和适度活动，祝您顺心安康。"
            answer = clean_for_tts(raw_answer, settings.deepseek_max_chars)
            tts_result = await self._maybe_speak(settings, answer, speak, did)
            return {
                "ok": True,
                "configured": configured,
                "mode": "mock",
                "model": settings.deepseek_model,
                "question": q,
                "answer": answer,
                **tts_result,
            }

        if not configured:
            answer = "DeepSeek 密钥尚未配置，请在服务器 .env 中填入 DEEPSEEK_API_KEY 后使用。"
            return {
                "ok": False,
                "configured": False,
                "mode": "unconfigured",
                "model": settings.deepseek_model,
                "question": q,
                "answer": answer,
                "tts_dispatched": False,
            }

        system_prompt = (
            "你是一位贴心、耐心、礼貌的家庭陪伴助手，正在通过语音音箱回答家中长辈的问题。"
            f"请用温和自然的中文口语直接回答，总字数控制在 {settings.deepseek_max_chars} 字以内。"
            "严格禁止输出任何 Markdown 标记、星号、井号、列表编号、网址或表情符号。"
        )
        endpoint = f"{settings.deepseek_base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.deepseek_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": settings.deepseek_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": q},
            ],
            "temperature": 0.6,
            "max_tokens": 220,
        }

        try:
            status, data = await http_request_json(
                "POST",
                endpoint,
                headers=headers,
                json_body=payload,
                timeout=float(settings.deepseek_timeout),
            )
            if status != 200 or not isinstance(data, dict):
                detail = data.get("error", {}).get("message") if isinstance(data, dict) else str(data)
                return {
                    "ok": False,
                    "configured": True,
                    "mode": "error",
                    "model": settings.deepseek_model,
                    "question": q,
                    "answer": "小爱现在网络有点慢，请过一会儿再问一次。",
                    "error": detail or f"HTTP {status}",
                    "tts_dispatched": False,
                }

            choices = data.get("choices") or []
            raw_content = ""
            if choices:
                raw_content = str(choices[0].get("message", {}).get("content", ""))
            answer = clean_for_tts(raw_content, settings.deepseek_max_chars)
            if not answer:
                answer = "这个问题我暂时没想明白，您可以换个说法再问我。"
            tts_result = await self._maybe_speak(settings, answer, speak, did)
            return {
                "ok": True,
                "configured": True,
                "mode": "live",
                "model": settings.deepseek_model,
                "question": q,
                "answer": answer,
                **tts_result,
            }
        except Exception as exc:
            return {
                "ok": False,
                "configured": True,
                "mode": "error",
                "model": settings.deepseek_model,
                "question": q,
                "answer": "小爱连接暂时不太稳，请稍后再试。",
                "error": str(exc),
                "tts_dispatched": False,
            }

    async def _maybe_speak(
        self,
        settings: Settings,
        answer: str,
        speak: bool,
        did: str,
    ) -> Dict[str, Any]:
        if not (speak and settings.deepseek_tts_enabled):
            return {"tts_dispatched": False}
        if not self._xiaomusic.is_configured(settings) and not did.strip():
            return {"tts_dispatched": False, "tts_note": "XiaoMusic MI_DID 未配置"}
        res = await self._xiaomusic.play_tts(settings, answer, did=did)
        return {
            "tts_dispatched": bool(res.get("ok")),
            "tts_detail": res,
        }
