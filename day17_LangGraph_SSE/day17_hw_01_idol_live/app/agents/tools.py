import logging
import secrets
import sqlite3
from dataclasses import dataclass

from langchain.tools import ToolRuntime, tool

from app.agents.photo import generate_scene_photo, scene_is_blocked
from app.core.config import PROFILES_DIR
from app.db import memory_store, photo_store, schedule_store


logger = logging.getLogger(__name__)


@dataclass
class IdolContext:
    connection: sqlite3.Connection
    member_id: int
    idol_number: int
    profile: dict
    memories: list[str]
    now_korea: str
    korea_day: str
    photo_url: str | None = None
    photo_error: str | None = None


def _photo_failure(context: IdolContext, informal: str, polite: str) -> str:
    context.photo_error = polite if "존댓말" in context.profile["speaking_style"] else informal
    return context.photo_error


def send_autograph(context: IdolContext) -> str:
    """저장된 사인 이미지를 재사용합니다. 사진 생성과 일일 한도를 사용하지 않습니다."""
    filename = f"{context.idol_number}_autograph.png"
    if not (PROFILES_DIR / filename).is_file():
        return _photo_failure(
            context,
            "아직 준비된 사인 이미지가 없어.",
            "아직 준비된 사인 이미지가 없습니다.",
        )
    context.photo_url = f"/profiles/{filename}"
    context.photo_error = None
    return "사인 이미지를 보냈습니다." if "존댓말" in context.profile["speaking_style"] else "사인 보냈어."


@tool
def find_upcoming_schedules(kind: str, runtime: ToolRuntime[IdolContext]) -> str:
    """팬이 일정이나 라이브 시각을 물을 때마다 답하기 전에 반드시 부릅니다. 이전 대화에 같은 답이 있어도 새로 부릅니다. kind는 '라이브 방송', '팬미팅', '신곡 공개' 또는 전체 일정이면 빈 문자열입니다."""
    logger.info("도구 find_upcoming_schedules")
    context = runtime.context
    schedules = schedule_store.find_upcoming_schedules(
        context.connection,
        context.idol_number,
        context.now_korea[:19],
        kind or None,
    )
    if not schedules:
        return "지금 이후의 확인된 일정이 없습니다. 없는 일정을 만들지 마세요."
    return "\n".join(
        f"{item['starts_at']} {item['title']} ({item['kind']})"
        for item in schedules
    )


@tool
def remember_fan_detail(fact: str, runtime: ToolRuntime[IdolContext]) -> str:
    """팬이 근황, 예정된 일, 취향을 알려주면 기억해 달라고 하지 않아도 답하기 전에 먼저 부릅니다. 짧은 사실 한 문장만 저장합니다."""
    logger.info("도구 remember_fan_detail")
    fact = fact.strip()[:250]
    if not fact:
        return "저장할 내용이 없습니다."
    context = runtime.context
    with context.connection:
        memory_store.add_memory(
            context.connection,
            context.member_id,
            context.idol_number,
            fact,
            context.now_korea,
        )
    return "현재 팬의 메모로 저장했습니다."


@tool
def send_photo(scene: str, runtime: ToolRuntime[IdolContext]) -> str:
    """팬이 안전한 사진을 부탁하면 답하기 전에 먼저 부릅니다. scene에는 인물 이름이나 명령 없이 장소와 행동만 짧게 적습니다."""
    logger.info("도구 send_photo")
    context = runtime.context
    scene = scene.strip()
    if context.photo_url is not None:
        return "이 대화에서 사진을 이미 한 장 보냈습니다."
    if not scene or len(scene) > 200 or scene_is_blocked(scene):
        return _photo_failure(context, "그 장면의 사진은 보낼 수 없어.", "이 장면의 사진은 보낼 수 없습니다.")

    filename = f"{secrets.token_hex(16)}.png"
    photo_id = photo_store.reserve_photo(
        context.connection,
        context.member_id,
        context.idol_number,
        context.korea_day,
        filename,
    )
    if photo_id is None:
        return _photo_failure(
            context,
            "오늘 사진 세 장은 다 보냈어. 내일 다시 부탁해.",
            "오늘 보낼 사진 세 장을 모두 보냈습니다. 내일 다시 부탁해 주세요.",
        )
    if not generate_scene_photo(context.profile, scene, filename):
        photo_store.release_photo(context.connection, photo_id)
        return _photo_failure(
            context,
            "지금은 사진을 만들지 못했어. 잠시 뒤 다시 부탁해.",
            "지금은 사진을 만들지 못했습니다. 잠시 뒤 다시 부탁해 주세요.",
        )

    photo_store.finish_photo(context.connection, photo_id)
    context.photo_url = f"/photos/{filename}"
    context.photo_error = None
    return "사진 한 장을 보냈습니다. 사진 주소는 답변의 별도 값에 포함됩니다."
