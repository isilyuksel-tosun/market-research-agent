from __future__ import annotations

import os
from typing import Any, Literal

from langgraph.graph import END, StateGraph

from agents.evaluator import evaluator_node
from agents.planner import planner_node
from agents.researcher import researcher_node
from agents.specialist import specialist_node
from agents.synthesizer import synthesizer_node
from app.state import AgentState


def _route_after_evaluator(
    state: AgentState,
) -> Literal["planner", "synthesizer"]:
    evaluation = state.get("evaluation") or {}
    recommendation = evaluation.get("recommendation", "proceed")
    retry_count = state.get("retry_count", 0)
    max_rounds = state.get("max_rounds", 3)

    if recommendation == "retry" and retry_count < max_rounds:
        return "planner"
    return "synthesizer"


def build_graph():
    """LangGraph StateGraph akışını oluşturur ve derler."""
    workflow = StateGraph(AgentState)

    workflow.add_node("planner", planner_node)
    workflow.add_node("researcher", researcher_node)
    workflow.add_node("specialist", specialist_node)
    workflow.add_node("evaluator", evaluator_node)
    workflow.add_node("synthesizer", synthesizer_node)

    workflow.set_entry_point("planner")
    workflow.add_edge("planner", "researcher")
    workflow.add_edge("researcher", "specialist")
    workflow.add_edge("specialist", "evaluator")
    workflow.add_conditional_edges(
        "evaluator",
        _route_after_evaluator,
        {
            "planner": "planner",
            "synthesizer": "synthesizer",
        },
    )
    workflow.add_edge("synthesizer", END)

    return workflow.compile()


research_graph = build_graph()


def run_research_pipeline(request_data: dict[str, Any]) -> dict[str, Any]:
    """Graph'ı verilen istek verisiyle çalıştırıp nihai state'i döndürür."""
    max_rounds = int(os.getenv("MAX_RESEARCH_ROUNDS", "3"))
    max_external = int(os.getenv("MAX_EXTERNAL_REQUESTS", "20"))
    mode = request_data.get("mode") or os.getenv("DEFAULT_MODE", "offline")

    initial_state: AgentState = {
        "question": request_data.get("question", ""),
        "request": request_data,
        "mode": mode,
        "status": "partial",
        "max_rounds": max_rounds,
        "max_external_requests": max_external,
        "external_requests_count": 0,
        "retry_count": 0,
        "sources": [],
        "observations": [],
        "estimates": [],
        "competitors": [],
        "conflicts": [],
        "evidence": [],
        "findings": [],
        "errors": [],
        "limitations": [],
        "run_log": [],
        "evaluation": {},
        "final_report": {},
        "markdown_report": "",
    }

    return research_graph.invoke(initial_state)
