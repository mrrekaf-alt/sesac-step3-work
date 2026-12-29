import logging
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from datetime import datetime
from zoneinfo import ZoneInfo

from langchain_core.messages import AIMessage, HumanMessage

from app.agents.idol_agent import Agent
from app.agents.tools import IdolContext
from app.db import idol_store, memory_store, message_store


logger = logging.getLogger(__name__)
TOOL_STATUS = {
    "find_upcoming_schedules": "일정을 찾고 있습니다",
    "remember_fan_detail": "이야기를 기억하고 있습니다",
    "send_photo": "사진을 그리고 있습니다",
    "send_autograph": "사인 이미지를 준비하고 있습니다",
}


def _photo_failure_reply(context: IdolContext) -> str:
    if context.photo_error:
        return context.photo_error
    if "존댓말" in context.profile["speaking_style"]:
        return "지금은 사진을 보내지 못했습니다. 다시 부탁해 주세요."
    return "지금은 사진을 보내지 못했어. 다시 부탁해."


def _prepare_context(
    connection: sqlite3.Connection,
    member_id: int,
    profile: dict,
    now_korea: str,
) -> tuple[IdolContext, list[HumanMessage | AIMessage]]:
    idol_number = profile["idol_number"]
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
    return context, past_messages


def _save_turn(
    connection: sqlite3.Connection,
    member_id: int,
    idol_number: int,
    message: str,
    reply: str,
    now_korea: str,
    photo_url: str | None,
) -> None:
    replied_at = datetime.now(ZoneInfo("Asia/Seoul")).isoformat(timespec="seconds")
    with connection:
        message_store.add_message(
            connection, member_id, idol_number, "fan", message, now_korea
        )
        message_store.add_message(
            connection, member_id, idol_number, "idol", reply, replied_at, photo_url
        )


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
    context, past_messages = _prepare_context(connection, member_id, profile, now_korea)
    logger.info("에이전트에 대화를 보냅니다")
    result = agent.invoke(
        {"messages": [*past_messages, HumanMessage(content=message)]},
        context=context,
    )
    reply = result["messages"][-1].text
    photo_url = context.photo_url
    if context.photo_error or (result.get("route") == "photo" and not photo_url):
        reply = _photo_failure_reply(context)
    if photo_url:
        reply = reply.replace(photo_url, "").strip()

    _save_turn(connection, member_id, idol_number, message, reply, now_korea, photo_url)
    return {"reply": reply, "photo_url": photo_url}


def stream_answer(
    agent: Agent,
    connection: sqlite3.Connection,
    member_id: int,
    profile: dict,
    message: str,
) -> Iterator[tuple[str, dict]]:
    stage = "prepare"
    try:
        now_korea = datetime.now(ZoneInfo("Asia/Seoul")).isoformat(timespec="seconds")
        context, past_messages = _prepare_context(connection, member_id, profile, now_korea)
        reply_parts = []
        photo_requested = False
        pending_photo_parts = []
        logger.info("에이전트에 실시간 대화를 보냅니다")
        stage = "generation"
        with closing(
            agent.stream(
                {"messages": [*past_messages, HumanMessage(content=message)]},
                context=context,
                stream_mode=["updates", "messages"],
                subgraphs=True,
                version="v2",
            )
        ) as stream:
            for part in stream:
                # 도구 실패 뒤 모델이 성공했다고 답하기 전에 실행을 끝냅니다.
                if context.photo_error:
                    break
                if part["type"] == "updates":
                    if not part["ns"]:
                        classification = part["data"].get("classify")
                        if classification:
                            photo_requested = classification["route"] in ("photo", "autograph")
                            if classification["route"] == "autograph":
                                yield "status", {
                                    "tool": "send_autograph",
                                    "message": TOOL_STATUS["send_autograph"],
                                }
                        # 고정 답변만 전송하고, 상위 그래프의 복사된 모델 결과는 건너뜁니다.
                        fixed_response = part["data"].get("refuse") or part["data"].get("autograph")
                        if fixed_response:
                            text = fixed_response["messages"][-1].text
                            reply_parts.append(text)
                            yield "token", {"text": text}
                        continue
                    for update in part["data"].values():
                        if not update:
                            continue
                        for item in update.get("messages", []):
                            if isinstance(item, AIMessage):
                                for call in item.tool_calls:
                                    name = call["name"]
                                    if name in TOOL_STATUS:
                                        yield "status", {
                                            "tool": name,
                                            "message": TOOL_STATUS[name],
                                        }
                elif part["type"] == "messages" and part["ns"]:
                    chunk, _metadata = part["data"]
                    if isinstance(chunk, AIMessage):
                        text = chunk.text
                        if text:
                            if photo_requested and not context.photo_url:
                                pending_photo_parts.append(text)
                                continue
                            if pending_photo_parts:
                                prefix = "".join(pending_photo_parts)
                                pending_photo_parts.clear()
                                reply_parts.append(prefix)
                                yield "token", {"text": prefix}
                            reply_parts.append(text)
                            yield "token", {"text": text}
        if context.photo_error or (photo_requested and not context.photo_url):
            text = _photo_failure_reply(context)
            reply_parts.append(text)
            yield "token", {"text": text}
        elif pending_photo_parts:
            text = "".join(pending_photo_parts)
            reply_parts.append(text)
            yield "token", {"text": text}
        reply = "".join(reply_parts)
        photo_url = context.photo_url

        stage = "save"
        _save_turn(
            connection, member_id, profile["idol_number"], message, reply, now_korea, photo_url
        )
    except Exception as error:
        logger.error("SSE 응답 실패 stage=%s exception_type=%s", stage, type(error).__name__)
        yield "error", {
            "code": "stream_failed",
            "message": "응답을 완성하지 못했습니다. 잠시 후 다시 시도해 주세요.",
        }
        return
    yield "done", {"photo_url": photo_url}


def get_history(
    connection: sqlite3.Connection,
    member_id: int,
    idol_number: int,
) -> list[dict] | None:
    if idol_store.get_idol(connection, idol_number) is None:
        return None
    return message_store.list_messages(connection, member_id, idol_number)
