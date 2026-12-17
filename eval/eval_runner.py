from __future__ import annotations

import json
from pathlib import Path

from app.graph import run_research_pipeline
from eval.metrics import compute_recall, compute_sourced_claim_ratio, numerical_match
from tools.domain_tools import calculate_cagr


PROJECT_ROOT = Path(__file__).resolve().parent.parent
GOLD_PATH = PROJECT_ROOT / "eval" / "golden_tasks.json"


def run_evaluation() -> dict:
    tasks = json.loads(GOLD_PATH.read_text(encoding="utf-8"))

    numeric_total = 0
    numeric_pass = 0
    recall_scores: list[float] = []
    sourced_ratios: list[float] = []
    unsupported_total = 0
    task_results: list[dict] = []

    for task in tasks:
        task_id = task["id"]
        inp = task["input"]
        exp = task["expected"]

        state = run_research_pipeline(inp)
        sources = state.get("sources", [])
        findings = state.get("findings", [])
        estimates = state.get("estimates", [])
        competitors = state.get("competitors", [])
        valid_ids = {s.get("id") for s in sources if s.get("id")}

        ratio, unsupported = compute_sourced_claim_ratio(findings, valid_ids)
        sourced_ratios.append(ratio)
        unsupported_total += unsupported

        notes: list[str] = []

        if "cagr" in exp:
            numeric_total += 1
            actual_cagr = estimates[0].get("value") if estimates else None
            if numerical_match(actual_cagr, exp["cagr"]):
                numeric_pass += 1
            else:
                notes.append(
                    f"CAGR uyuşmadı: actual={actual_cagr}, expected={exp['cagr']}"
                )

        if "cagr_test_case" in exp:
            tc = exp["cagr_test_case"]
            numeric_total += 1
            actual = calculate_cagr(tc["start"], tc["end"], tc["years"])
            if numerical_match(actual, tc["expected"]):
                numeric_pass += 1
            else:
                notes.append(
                    f"CAGR unit case uyuşmadı: actual={actual}, expected={tc['expected']}"
                )

        if "known_competitors" in exp:
            found_names = [c.get("name", "") for c in competitors]
            rec = compute_recall(found_names, exp["known_competitors"])
            recall_scores.append(rec)
            if rec < 1.0:
                notes.append(f"Rakip recall={rec:.2f}")

        if exp.get("must_flag_missing_scope"):
            missing = (state.get("plan") or {}).get("missing_scope_fields", [])
            if not missing:
                notes.append("Eksik kapsam işaretlenmedi.")

        task_results.append(
            {
                "id": task_id,
                "name": task["name"],
                "status": state.get("status"),
                "sourced_ratio": ratio,
                "unsupported_claims": unsupported,
                "notes": notes,
            }
        )

    avg_recall = sum(recall_scores) / len(recall_scores) if recall_scores else 1.0
    num_match_rate = numeric_pass / numeric_total if numeric_total else 1.0
    avg_sourced = sum(sourced_ratios) / len(sourced_ratios) if sourced_ratios else 1.0

    summary = {
        "total_tasks": len(tasks),
        "numeric_match_rate": round(num_match_rate, 4),
        "numeric_denominator": numeric_total,
        "competitor_recall": round(avg_recall, 4),
        "sourced_claim_ratio": round(avg_sourced, 4),
        "unsupported_claims_total": unsupported_total,
        "results": task_results,
    }
    return summary


if __name__ == "__main__":
    report = run_evaluation()
    print(json.dumps(report, indent=2, ensure_ascii=False))
