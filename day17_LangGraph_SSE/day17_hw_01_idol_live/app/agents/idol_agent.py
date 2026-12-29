from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from langchain_core.language_models import BaseChatModel
from langgraph.graph.state import CompiledStateGraph

from app.agents.prompts import idol_prompt
from app.agents.routing import build_routing_graph
from app.agents.tools import (
    IdolContext,
    find_upcoming_schedules,
    remember_fan_detail,
    send_photo,
)


Agent = CompiledStateGraph[Any, Any, Any, Any]


def build_agent(llm: BaseChatModel, run_limit: int) -> Agent:
    agent = create_agent(
        llm,
        [find_upcoming_schedules, remember_fan_detail, send_photo],
        middleware=[idol_prompt, ModelCallLimitMiddleware(run_limit=run_limit)],
        context_schema=IdolContext,
    )
    return build_routing_graph(agent)
