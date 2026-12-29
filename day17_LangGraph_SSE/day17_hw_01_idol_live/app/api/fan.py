import sqlite3
from collections.abc import Iterator

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.sse import EventSourceResponse, ServerSentEvent

from app.api.deps import get_current_member, get_existing_idol
from app.api.schemas import (
    ChatResponse,
    MemoryListResponse,
    MessageHistoryResponse,
    MessageRequest,
)
from app.core.deps import AgentDep, get_database
from app.services.chat_service import answer, get_history, stream_answer
from app.services.fan_service import get_memories, remove_memory


router = APIRouter(tags=["팬"])


@router.post(
    "/idols/{idol_number}/messages/stream",
    response_class=EventSourceResponse,
    responses={401: {"description": "토큰 오류"}, 404: {"description": "아이돌 없음"}},
)
def send_message_stream(
    request: MessageRequest,
    agent: AgentDep,
    member: dict = Depends(get_current_member),
    profile: dict = Depends(get_existing_idol),
    connection: sqlite3.Connection = Depends(get_database),
) -> Iterator[ServerSentEvent]:
    for event, data in stream_answer(
        agent, connection, member["member_id"], profile, request.message
    ):
        yield ServerSentEvent(event=event, data=data)


@router.post("/idols/{idol_number}/messages", response_model=ChatResponse)
def send_message(
    idol_number: int,
    request: MessageRequest,
    agent: AgentDep,
    member: dict = Depends(get_current_member),
    connection: sqlite3.Connection = Depends(get_database),
) -> dict:
    response = answer(
        agent, connection, member["member_id"], idol_number, request.message
    )
    if response is None:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다.")
    return response


@router.get("/idols/{idol_number}/messages", response_model=MessageHistoryResponse)
def read_messages(
    idol_number: int,
    member: dict = Depends(get_current_member),
    connection: sqlite3.Connection = Depends(get_database),
) -> dict:
    messages = get_history(connection, member["member_id"], idol_number)
    if messages is None:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다.")
    return {"messages": messages}


@router.get("/idols/{idol_number}/memories", response_model=MemoryListResponse)
def read_memories(
    idol_number: int,
    member: dict = Depends(get_current_member),
    connection: sqlite3.Connection = Depends(get_database),
) -> dict:
    memories = get_memories(connection, member["member_id"], idol_number)
    if memories is None:
        raise HTTPException(status_code=404, detail="아이돌을 찾을 수 없습니다.")
    return {"memories": memories}


@router.delete(
    "/idols/{idol_number}/memories/{memory_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_memory(
    idol_number: int,
    memory_id: int,
    member: dict = Depends(get_current_member),
    connection: sqlite3.Connection = Depends(get_database),
) -> Response:
    deleted = remove_memory(
        connection,
        member["member_id"],
        idol_number,
        memory_id,
    )
    if not deleted:
        raise HTTPException(status_code=404, detail="메모를 찾을 수 없습니다.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
