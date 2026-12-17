from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.state import AgentState


def planner_node(state: AgentState) -> dict[str, Any]:
    request = state.get("request", {})
    question = (state.get("question") or request.get("question") or "").strip()
    retry_count = state.get("retry_count", 0)
    run_log = list(state.get("run_log", []))
    limitations = list(state.get("limitations", []))

    product = request.get("product_or_sector")
    country = request.get("country")
    period = request.get("period")
    unit = request.get("unit")

    # Sorudan basit çıkarım (alan boşsa)
    q_lower = question.lower()
    if not product and any(
        k in q_lower for k in ["şarj", "ev", "elektrikli araç", "charging"]
    ):
        product = "Elektrikli araç şarj altyapısı"
    if not country and any(k in q_lower for k in ["almanya", "germany", "de"]):
        country = "DE"

    missing_fields: list[str] = []
    if not product:
        missing_fields.append("product_or_sector")
    if not country:
        missing_fields.append("country")
    if not period:
        missing_fields.append("period")
    if not unit:
        missing_fields.append("unit")

    if missing_fields:
        msg = f"Kapsamda eksik alanlar tespit edildi: {', '.join(missing_fields)}."
        if msg not in limitations:
            limitations.append(msg)

    round_goal = (
        "Eksik/hatalı kanıtları gider ve veri boşluklarını yeniden kontrol et"
        if retry_count > 0
        else "Resmî veya offline fixture verisini topla ve temel göstergeleri çıkar"
    )

    plan = {
        "market_scope": product or "belirsiz",
        "country": country or "belirsiz",
        "period": period or "2020-2024 (varsayılan)",
        "unit": unit or "count (vekil gösterge)",
        "missing_scope_fields": missing_fields,
        "sub_tasks": [
            "MR-01: Pazar tanımı, coğrafya, dönem ve birimi doğrula",
            "MR-02: MCP araçları ile veri seti ve kaynak kayıtlarını topla",
            "MR-03: Uyumsuz birimleri ayır; gelir ile vekil göstergeyi karıştırma",
            "MR-04: Uygun serilerde CAGR hesapla ve varsayımları kaydet",
            "MR-05: Rakipleri kanıtla; çelişkili verileri görünür kıl",
            "MR-06: Kaynaklı rapor (.md), JSON ve CSV çıktısını üret",
        ],
        "required_tools": ["get_ev_charging_fixture", "compute_cagr_tool"],
        "round_goal": round_goal,
    }

    run_log.append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "step": "planner",
            "round_number": retry_count + 1,
            "action": "Plan oluşturuldu",
            "status": "warning" if missing_fields else "ok",
            "details": f"Eksik alanlar: {missing_fields}"
            if missing_fields
            else "Kapsam tam",
        }
    )

    return {
        "plan": plan,
        "limitations": limitations,
        "run_log": run_log,
    }
