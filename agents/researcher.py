from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.state import AgentState
from tools.mcp_client import call_mcp_tool


def researcher_node(state: AgentState) -> dict[str, Any]:
    mode = state.get("mode", "offline")
    retry_count = state.get("retry_count", 0)
    max_external = state.get("max_external_requests", 20)
    external_count = state.get("external_requests_count", 0)

    sources = list(state.get("sources", []))
    observations = list(state.get("observations", []))
    competitors = list(state.get("competitors", []))
    conflicts = list(state.get("conflicts", []))
    evidence = list(state.get("evidence", []))
    errors = list(state.get("errors", []))
    limitations = list(state.get("limitations", []))
    run_log = list(state.get("run_log", []))

    # Tekrar turunda aynı kaynağı mükerrer ekleme
    existing_source_ids = {s.get("id") for s in sources}

    if external_count >= max_external:
        limitations.append(
            f"Dış istek sınırına ({max_external}) ulaşıldı; yeni çağrı yapılmadı."
        )
        return {
            "limitations": limitations,
            "run_log": run_log,
        }

    # MCP üzerinden offline fixture verisini al
    mcp_res = call_mcp_tool(
        tool_name="get_ev_charging_fixture",
        arguments={"fixture_name": "ev_charging_de.json"},
    )
    external_count += 1

    if mcp_res.get("error"):
        errors.append(
            f"MCP çağrısı uyarısı ({mcp_res.get('transport')}): {mcp_res['error']}"
        )

    data = mcp_res.get("data") or {}
    src = data.get("source")
    if src and src.get("id") not in existing_source_ids:
        sources.append(src)
        evidence.append(
            {
                "source_id": src.get("id"),
                "transport": mcp_res.get("transport"),
                "is_synthetic": src.get("is_synthetic", True),
            }
        )
        if src.get("is_synthetic"):
            note = "Canlı kaynak yerine sentetik offline fixture kullanıldı; gerçek piyasa verisi olarak sunulmamalıdır."
            if note not in limitations:
                limitations.append(note)

    if not observations:
        observations.extend(data.get("observations", []))
    if not competitors:
        competitors.extend(data.get("competitors", []))
    if not conflicts:
        conflicts.extend(data.get("conflicts", []))

    # Live mod seçiliyse World Bank makro göstergesi dene (gelirle karıştırılmaz)
    if mode == "live" and external_count < max_external:
        wb_res = call_mcp_tool(
            tool_name="fetch_worldbank_indicator",
            arguments={
                "country_code": "DEU",
                "indicator": "NY.GDP.MKTP.CD",
                "date_range": "2020:2024",
            },
        )
        external_count += 1
        wb_data = wb_res.get("data") or {}
        if wb_data.get("status") == "error" or wb_res.get("error"):
            err_msg = wb_data.get("error") or wb_res.get("error")
            errors.append(f"World Bank canlı erişim hatası: {err_msg}")
            limitations.append(
                "World Bank canlı verisi alınamadı; yalnızca offline fixture ile devam edildi."
            )

    run_log.append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "step": "researcher",
            "round_number": retry_count + 1,
            "action": f"Veri toplandı (transport={mcp_res.get('transport')})",
            "status": "warning" if mcp_res.get("error") else "ok",
            "details": f"Gözlem sayısı: {len(observations)}, Rakip sayısı: {len(competitors)}",
        }
    )

    return {
        "sources": sources,
        "observations": observations,
        "competitors": competitors,
        "conflicts": conflicts,
        "evidence": evidence,
        "errors": errors,
        "limitations": limitations,
        "external_requests_count": external_count,
        "run_log": run_log,
    }
