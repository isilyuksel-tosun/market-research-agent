from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.state import AgentState


def evaluator_node(state: AgentState) -> dict[str, Any]:
    sources = state.get("sources", [])
    findings = state.get("findings", [])
    plan = state.get("plan", {})
    retry_count = state.get("retry_count", 0)
    max_rounds = state.get("max_rounds", 3)
    run_log = list(state.get("run_log", []))

    source_ids = {s.get("id") for s in sources if s.get("id")}
    issues: list[str] = []

    if plan.get("missing_scope_fields"):
        issues.append(f"Eksik kapsam alanları: {plan['missing_scope_fields']}")

    if not sources:
        issues.append("Hiç kaynak kaydı (source) bulunamadı.")

    checked = len(findings)
    sourced = 0
    unsupported = 0
    for f in findings:
        f_sources = set(f.get("source_ids", []))
        if f_sources and f_sources.issubset(source_ids):
            sourced += 1
        else:
            unsupported += 1
            issues.append(f"Kaynaksız veya geçersiz kaynaklı bulgu: {f.get('id')}")

    if not sources and retry_count + 1 < max_rounds:
        recommendation = "retry"
        passed = False
        new_retry = retry_count + 1
    elif unsupported > 0 and retry_count + 1 < max_rounds:
        recommendation = "retry"
        passed = False
        new_retry = retry_count + 1
    elif issues:
        recommendation = "stop_partial"
        passed = False
        new_retry = retry_count
    else:
        recommendation = "proceed"
        passed = True
        new_retry = retry_count

    evaluation = {
        "passed": passed,
        "issues": issues,
        "recommendation": recommendation,
        "checked_claims": checked,
        "sourced_claims": sourced,
        "unsupported_claims": unsupported,
    }

    run_log.append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "step": "evaluator",
            "round_number": retry_count + 1,
            "action": f"Değerlendirme sonucu: {recommendation}",
            "status": "ok" if passed else "warning",
            "details": f"Kaynaklı: {sourced}/{checked}, Sorun sayısı: {len(issues)}",
        }
    )

    return {
        "evaluation": evaluation,
        "retry_count": new_retry,
        "run_log": run_log,
    }
