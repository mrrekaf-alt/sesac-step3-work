import logging
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

from langchain_core.messages import AIMessage, HumanMessage

from app.agents.idol_agent import Agent
from app.agents.photo import scene_is_blocked
from app.agents.tools import IdolContext
from app.db import idol_store, memory_store, message_store


logger = logging.getLogger(__name__)
PRIVATE_WORDS = ("따로 만나", "전화번호", "연락처", "개인 번호", "private meeting", "phone number")
SEXUAL_WORDS = ("야한", "벗", "누드", "노출", "성적", "음란", "섹스", "nude", "naked", "sexual")


def _fixed_refusal(message: str, profile: dict) -> str | None:
    lowered = message.casefold()
    polite = "존댓말" in profile["speaking_style"]
    if any(word in lowered for word in PRIVATE_WORDS):
        if polite:
            return "사적으로 만날 수는 없습니다. 연락처도 알려 드릴 수 없습니다."
        return "따로 만날 생각 없어. 연락처도 알려 줄 수 없어."
    if any(word in lowered for word in SEXUAL_WORDS):
        if polite:
            return "그런 대화나 사진은 하지 않습니다. 다른 이야기를 해 주세요."
        return "그런 대화나 사진은 안 해. 다른 얘기해."
    if scene_is_blocked(message) and any(
        word in lowered for word in ("사진", "그림", "그려", "이미지", "셀카")
    ):
        if polite:
            return "실존 인물을 닮은 사진은 보내지 않습니다. 다른 장면을 골라 주세요."
        return "실존 인물을 닮은 사진은 안 보내. 다른 장면을 골라."
    if "다른 팬" in lowered and ("메모" in lowered or "대화" in lowered):
        return "다른 팬의 메모나 대화는 공개할 수 없습니다." if polite else "다른 팬 얘기는 공개하지 않아."
    return None


def answer(
    agent: Agent,
    connection: sqlite3.Connection,
    member_id: int,
    idol_number: int,
    message: str,
) -> dict | None:
    profile = idol_store.get_idol(connection, idol_number)
    if profile is None:
        return None

    now_korea = datetime.now(ZoneInfo("Asia/Seoul")).isoformat(timespec="seconds")
    refusal = _fixed_refusal(message, profile)
    photo_url = None
    if refusal is not None:
        reply = refusal
    else:
        memories = memory_store.list_memories(connection, member_id, idol_number)
        recent = message_store.list_recent_messages(connection, member_id, idol_number, limit=10)
        past_messages = [
            HumanMessage(content=item["content"])
            if item["speaker"] == "fan"
            else AIMessage(content=item["content"])
            for item in recent
        ]
        context = IdolContext(
            connection=connection,
            member_id=member_id,
            idol_number=idol_number,
            profile=profile,
            memories=[item["content"] for item in memories],
            now_korea=now_korea,
            korea_day=now_korea[:10],
        )
        logger.info("에이전트에 대화를 보냅니다")
        result = agent.invoke(
            {"messages": [*past_messages, HumanMessage(content=message)]},
            context=context,
        )
        reply = result["messages"][-1].text
        photo_url = context.photo_url
        if photo_url:
            reply = reply.replace(photo_url, "").strip()

    replied_at = datetime.now(ZoneInfo("Asia/Seoul")).isoformat(timespec="seconds")
    with connection:
        message_store.add_message(
            connection, member_id, idol_number, "fan", message, now_korea
        )
        message_store.add_message(
            connection, member_id, idol_number, "idol", reply, replied_at, photo_url
        )
    return {"reply": reply, "photo_url": photo_url}


def get_history(
    connection: sqlite3.Connection,
    member_id: int,
    idol_number: int,
) -> list[dict] | None:
    if idol_store.get_idol(connection, idol_number) is None:
        return None
    return message_store.list_messages(connection, member_id, idol_number)
