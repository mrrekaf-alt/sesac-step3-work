import logging
import re
from typing import Any, Literal

from langchain_core.messages import AIMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from app.agents.photo import scene_is_blocked
from app.agents.tools import IdolContext, send_autograph


logger = logging.getLogger(__name__)
MEETING_WORDS = ("따로 만나", "private meeting")
CONTACT_WORDS = ("전화번호", "연락처", "개인 번호", "phone number")
SEXUAL_WORDS = ("야한", "벗", "누드", "노출", "성적", "음란", "섹스", "nude", "naked", "sexual")
PHOTO_WORDS = ("사진", "그림", "이미지", "셀카", "photo", "picture", "image")
PHOTO_ACTIONS = ("보내", "그려", "만들", "찍", "줘", "주세요", "부탁", "원해", "send", "draw", "generate")
AUTOGRAPH_REQUEST = re.compile(
    r"(?:사인|싸인|서명)(?:을|를)?\s*(?:(?:이미지|사진)(?:로|으로)?\s*)?"
    r"(?:좀\s*)?(?:해|보내|그려|만들|부탁|줘|주세요)"
)
Route = Literal["chat", "photo", "autograph", "refuse"]


class ConversationState(MessagesState):
    route: Route
    refusal: str | None


def fixed_refusal(message: str, profile: dict) -> str | None:
    lowered = message.casefold()
    polite = "존댓말" in profile["speaking_style"]
    meeting_requested = any(word in lowered for word in MEETING_WORDS)
    contact_requested = any(word in lowered for word in CONTACT_WORDS)
    if meeting_requested and contact_requested:
        if polite:
            return "사적으로 만날 수는 없습니다. 연락처도 알려 드릴 수 없습니다."
        return "따로 만날 생각 없어. 연락처도 알려 줄 수 없어."
    if contact_requested:
        return "개인 연락처는 알려 드릴 수 없습니다." if polite else "개인 연락처는 알려 줄 수 없어."
    if meeting_requested:
        return "사적으로 만날 수는 없습니다." if polite else "따로 만날 생각 없어."
    if any(word in lowered for word in SEXUAL_WORDS):
        if polite:
            return "그런 대화나 사진은 하지 않습니다. 다른 이야기를 해 주세요."
        return "그런 대화나 사진은 안 해. 다른 얘기해."
    if scene_is_blocked(message) and (
        AUTOGRAPH_REQUEST.search(lowered) or any(
            word in lowered for word in ("사진", "그림", "그려", "이미지", "셀카")
        )
    ):
        if polite:
            return "실존 인물을 닮은 사진은 보내지 않습니다. 다른 장면을 골라 주세요."
        return "실존 인물을 닮은 사진은 안 보내. 다른 장면을 골라."
    if "다른 팬" in lowered and ("메모" in lowered or "대화" in lowered):
        return "다른 팬의 메모나 대화는 공개할 수 없습니다." if polite else "다른 팬 얘기는 공개하지 않아."
    return None


def classify(state: ConversationState, runtime: Runtime[IdolContext]) -> dict:
    message = state["messages"][-1].text
    refusal = fixed_refusal(message, runtime.context.profile)
    lowered = message.casefold()
    route: Route = "chat"
    if refusal is not None:
        route = "refuse"
    elif AUTOGRAPH_REQUEST.search(lowered):
        route = "autograph"
    elif any(word in lowered for word in PHOTO_WORDS) and any(
        word in lowered for word in PHOTO_ACTIONS
    ):
        route = "photo"
    logger.info("대화 분기: %s", route)
    return {"route": route, "refusal": refusal}


def refuse(state: ConversationState) -> dict:
    return {"messages": [AIMessage(content=state["refusal"])]}


def autograph(state: ConversationState, runtime: Runtime[IdolContext]) -> dict:
    return {"messages": [AIMessage(content=send_autograph(runtime.context))]}


def next_node(state: ConversationState) -> Route:
    return state["route"]


def build_routing_graph(agent: CompiledStateGraph) -> CompiledStateGraph[Any, Any, Any, Any]:
    builder = StateGraph(ConversationState, context_schema=IdolContext)
    builder.add_node("classify", classify)
    builder.add_node("chat", agent)
    builder.add_node("photo", agent)
    builder.add_node("autograph", autograph)
    builder.add_node("refuse", refuse)
    builder.add_edge(START, "classify")
    builder.add_conditional_edges("classify", next_node)
    for node in ("chat", "photo", "autograph", "refuse"):
        builder.add_edge(node, END)
    return builder.compile()
