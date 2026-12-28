from collections.abc import Iterator
import sqlite3
from typing import Annotated

from fastapi import Depends
from langchain_core.language_models import BaseChatModel
from langchain_upstage import ChatUpstage

from app.agents.idol_agent import Agent, build_agent
from app.core.config import Settings
from app.db.database import connect_database


def get_database() -> Iterator[sqlite3.Connection]:
    connection = connect_database()
    try:
        yield connection
    finally:
        connection.close()


def get_settings() -> Settings:
    return Settings()


SettingsDep = Annotated[Settings, Depends(get_settings, scope="lifespan")]


def get_llm(settings: SettingsDep) -> BaseChatModel:
    if settings.upstage_api_key is None:
        raise RuntimeError("저장소 맨 위 .env에 UPSTAGE_API_KEY가 필요합니다.")
    return ChatUpstage(
        model=settings.answer_model,
        api_key=settings.upstage_api_key,
        base_url="https://api.upstage.ai/v1",
        temperature=0,
    )


LLMDep = Annotated[BaseChatModel, Depends(get_llm, scope="lifespan")]


def get_agent(llm: LLMDep, settings: SettingsDep) -> Agent:
    return build_agent(llm, settings.model_call_limit)


AgentDep = Annotated[Agent, Depends(get_agent, scope="lifespan")]
