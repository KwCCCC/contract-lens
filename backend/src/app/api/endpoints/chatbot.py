from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.chatbot.service import chatbot_reply
from app.services.package import (
    MAX_MESSAGES,
    count_used_messages,
    verify_package_token,
)

router = APIRouter(prefix="/chatbot", tags=["chatbot"])


class ChatbotRequest(BaseModel):
    package_token: str
    message: str


class ChatbotResponse(BaseModel):
    content: str
    used: int
    limit: int


@router.post("/messages", response_model=ChatbotResponse)
async def post_message(body: ChatbotRequest) -> ChatbotResponse:
    pkg = verify_package_token(body.package_token)
    if pkg is None:
        raise HTTPException(status_code=401, detail={"code": "invalid_package_token"})
    used = count_used_messages(pkg.id)
    if used >= MAX_MESSAGES:
        raise HTTPException(status_code=429, detail={"code": "message_limit_reached"})
    result = await chatbot_reply(user_message=body.message, package_id=pkg.id)
    return ChatbotResponse(content=result["content"], used=used + 1, limit=MAX_MESSAGES)
