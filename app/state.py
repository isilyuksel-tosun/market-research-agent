from __future__ import annotations

from typing import Any, Literal, TypedDict


class AgentState(TypedDict, total=False):
    # Ortak Standart temel alanları
    question: str
    plan: dict[str, Any]
    evidence: list[dict[str, Any]]
    findings: list[dict[str, Any]]
    errors: list[str]
    evaluation: dict[str, Any]
    retry_count: int
    final_report: dict[str, Any]

    # MR şartnamesi ve akış kontrol alanları
    request: dict[str, Any]
    mode: Literal["live", "offline", "mock"]
    status: Literal["complete", "partial", "blocked"]
    max_rounds: int
    max_external_requests: int
    external_requests_count: int
    sources: list[dict[str, Any]]
    observations: list[dict[str, Any]]
    estimates: list[dict[str, Any]]
    competitors: list[dict[str, Any]]
    conflicts: list[dict[str, Any]]
    limitations: list[str]
    run_log: list[dict[str, Any]]
    markdown_report: str
