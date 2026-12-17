from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.state import AgentState
from tools.domain_tools import export_observations_csv


def synthesizer_node(state: AgentState) -> dict[str, Any]:
    request = state.get("request", {})
    plan = state.get("plan", {})
    sources = state.get("sources", [])
    observations = state.get("observations", [])
    estimates = state.get("estimates", [])
    competitors = state.get("competitors", [])
    conflicts = state.get("conflicts", [])
    findings = state.get("findings", [])
    limitations = list(state.get("limitations", []))
    run_log = list(state.get("run_log", []))
    mode = state.get("mode", "offline")

    # CSV çıktısını kaydet
    csv_path = None
    if observations:
        csv_path = export_observations_csv(observations, filename="observations.csv")

    # Sentetik/offline veya eksik kapsam varsa durum "partial" olur
    has_synthetic = any(s.get("is_synthetic") for s in sources)
    if not sources or not observations:
        status = "blocked"
    elif mode != "live" or has_synthetic or plan.get("missing_scope_fields"):
        status = "partial"
    else:
        status = "complete"

    md_lines = [
        "# Market Research Report",
        "",
        f"- **Durum:** `{status}`",
        f"- **Mod:** `{mode}`",
        f"- **Kapsam:** {plan.get('market_scope', '-')} | **Ülke:** {plan.get('country', '-')} | **Dönem:** {plan.get('period', '-')}",
        f"- **CSV Çıktısı:** `{csv_path or 'üretilmedi'}`",
        "",
        "## Bulgular",
    ]
    if findings:
        for f in findings:
            md_lines.append(
                f"- **{f['id']}:** {f['claim']} *(Kaynak: {', '.join(f.get('source_ids', []))})*"
            )
    else:
        md_lines.append("- Doğrulanmış bulgu üretilemedi.")

    md_lines.extend(["", "## Hesaplamalar (CAGR)"])
    if estimates:
        for est in estimates:
            val = (
                f"%{est['value'] * 100:.2f}" if est.get("value") is not None else "null"
            )
            md_lines.append(f"- **{est['metric']}:** {val} — Formül: `{est['method']}`")
    else:
        md_lines.append("- Uygun seri bulunmadığı için hesaplama yapılmadı.")

    md_lines.extend(["", "## Rakipler"])
    if competitors:
        for c in competitors:
            md_lines.append(
                f"- **{c['name']}** ({c.get('geography', '-')}): {c['market_evidence']} *(Kaynak: {c['source_id']})*"
            )
    else:
        md_lines.append("- Kanıtlanmış rakip bulunamadı.")

    md_lines.extend(["", "## Çelişkiler"])
    if conflicts:
        for conf in conflicts:
            md_lines.append(
                f"- **{conf['indicator']}:** {conf['description']} — *{conf['resolution']}*"
            )
    else:
        md_lines.append("- Tespit edilen çelişki yok.")

    md_lines.extend(["", "## Kaynaklar"])
    for s in sources:
        syn = "sentetik" if s.get("is_synthetic") else "gerçek"
        md_lines.append(f"- **{s['id']}** ({syn}): {s['title']} — `{s['locator']}`")

    md_lines.extend(["", "## Sınırlamalar ve Belirsizlikler"])
    for lim in limitations:
        md_lines.append(f"- {lim}")

    markdown_report = "\n".join(md_lines)

    run_log.append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "step": "synthesizer",
            "round_number": state.get("retry_count", 0) + 1,
            "action": "Nihai rapor ve CSV üretildi",
            "status": "ok",
            "details": f"status={status}, csv={csv_path}",
        }
    )

    final_report = {
        "request": request,
        "as_of": datetime.now(timezone.utc).date().isoformat(),
        "status": status,
        "mode": mode,
        "market_definition": f"{plan.get('market_scope', '')} ({plan.get('country', '')}, {plan.get('period', '')})",
        "sources": sources,
        "observations": observations,
        "estimates": estimates,
        "competitors": competitors,
        "conflicts": conflicts,
        "findings": findings,
        "opportunities": [],
        "risks": [],
        "limitations": limitations,
        "run_log": run_log,
        "markdown_report": markdown_report,
    }

    return {
        "status": status,
        "final_report": final_report,
        "markdown_report": markdown_report,
        "run_log": run_log,
    }
