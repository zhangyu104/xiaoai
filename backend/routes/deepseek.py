"""DeepSeek 语音问答网关路由：支持 POST JSON 问答与 XiaoMusic httpget 快速触发钩子。"""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel

router = APIRouter(prefix="/api/deepseek", tags=["deepseek"])


class AskRequest(BaseModel):
    question: str
    speak: bool = False
    did: str = ""
    mock: bool = False


@router.get("/status")
async def get_deepseek_status(request: Request) -> Dict[str, Any]:
    settings = request.app.state.settings
    deepseek_service = request.app.state.deepseek_service
    return deepseek_service.get_status(settings)


@router.post("/ask")
async def ask_deepseek(request: Request, payload: AskRequest) -> Dict[str, Any]:
    settings = request.app.state.settings
    deepseek_service = request.app.state.deepseek_service
    return await deepseek_service.ask(
        settings=settings,
        question=payload.question,
        speak=payload.speak,
        did=payload.did,
        mock=payload.mock,
    )


@router.get("/hook")
async def deepseek_httpget_hook(
    request: Request,
    q: str = Query(..., description="语音提问内容"),
    speak: bool = Query(default=False, description="是否通过 XiaoMusic TTS 播报"),
    did: str = Query(default="", description="可选指定 LX04 设备 ID"),
    mock: bool = Query(default=False, description="是否启用离线演示模式"),
) -> Dict[str, Any]:
    settings = request.app.state.settings
    deepseek_service = request.app.state.deepseek_service
    return await deepseek_service.ask(
        settings=settings,
        question=q,
        speak=speak,
        did=did,
        mock=mock,
    )
