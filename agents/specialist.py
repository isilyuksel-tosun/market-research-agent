from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.state import AgentState
from tools.domain_tools import is_revenue_unit, split_compatible_series
from tools.mcp_client import call_mcp_tool


def specialist_node(state: AgentState) -> dict[str, Any]:
    observations = list(state.get("observations", []))
    competitors = list(state.get("competitors", []))
    conflicts = list(state.get("conflicts", []))
    estimates = list(state.get("estimates", []))
    findings = list(state.get("findings", []))
    limitations = list(state.get("limitations", []))
    run_log = list(state.get("run_log", []))
    retry_count = state.get("retry_count", 0)

    grouped = split_compatible_series(observations)

    new_estimates: list[dict[str, Any]] = []
    new_findings: list[dict[str, Any]] = []
    has_revenue_series = False

    for idx, (series_key, rows) in enumerate(grouped.items(), start=1):
        if not rows:
            continue
        indicator, geo, unit = series_key.split("|")
        if is_revenue_unit(unit):
            has_revenue_series = True

        numeric_rows = [
            r
            for r in rows
            if isinstance(r.get("value"), (int, float))
            and str(r.get("period", "")).isdigit()
        ]
        if len(numeric_rows) >= 2:
            first = numeric_rows[0]
            last = numeric_rows[-1]
            years_diff = int(last["period"]) - int(first["period"])

            cagr_res = call_mcp_tool(
                tool_name="compute_cagr_tool",
                arguments={
                    "start_value": first["value"],
                    "end_value": last["value"],
                    "years_diff": years_diff,
                },
            )
            cagr_val = (cagr_res.get("data") or {}).get("cagr")
            src_ids = list(
                {r.get("source_id") for r in numeric_rows if r.get("source_id")}
            )

            new_estimates.append(
                {
                    "metric": "CAGR",
                    "method": f"({last['value']} / {first['value']}) ** (1 / {years_diff}) - 1",
                    "inputs": {
                        "indicator": indicator,
                        "geo": geo,
                        "unit": unit,
                        "start_period": first["period"],
                        "start_value": first["value"],
                        "end_period": last["period"],
                        "end_value": last["value"],
                        "years_diff": years_diff,
                    },
                    "assumptions": [
                        "Yalnızca aynı gösterge, ülke ve birimdeki veriler birleştirildi.",
                        "İlk değer <= 0 ise CAGR null (None) döner.",
                    ],
                    "value": cagr_val,
                    "range": None,
                    "source_ids": src_ids,
                }
            )

            pct_text = (
                f"%{cagr_val * 100:.2f}"
                if cagr_val is not None
                else "hesaplanamadı (null)"
            )
            proxy_note = (
                " (vekil gösterge; pazar geliri değildir)"
                if first.get("is_proxy")
                else ""
            )
            new_findings.append(
                {
                    "id": f"FND-{idx:03d}",
                    "claim": (
                        f"{geo} için {indicator} serisi {first['period']}-{last['period']} döneminde "
                        f"{first['value']} {unit} -> {last['value']} {unit} oldu; yıllık bileşik büyüme (CAGR) "
                        f"{pct_text}{proxy_note}."
                    ),
                    "source_ids": src_ids,
                    "calculation_trace": f"CAGR({first['value']}, {last['value']}, {years_diff}) = {cagr_val}",
                    "confidence": "medium",
                }
            )

    if observations and not has_revenue_series:
        msg = "Doğrulanmış pazar geliri verisi bulunamadı; adet (count) verileri vekil gösterge olarak raporlandı ve gelir gibi sunulmadı."
        if msg not in limitations:
            limitations.append(msg)

    # TAM/SAM/SOM için açık tanım ve girdi yok -> hesaplama yapılmaz
    tam_note = "TAM/SAM/SOM için yeterli ve açık tanımlı girdi bulunmadığından hesaplama yapılmadı."
    if tam_note not in limitations:
        limitations.append(tam_note)

    # Kanıtsız rakip kontrolü
    verified_competitors = [
        c for c in competitors if c.get("source_id") and c.get("market_evidence")
    ]

    run_log.append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "step": "specialist",
            "round_number": retry_count + 1,
            "action": "Normalizasyon ve büyüme analizi tamamlandı",
            "status": "ok",
            "details": f"Seri sayısı: {len(grouped)}, Tahmin/CAGR: {len(new_estimates)}, Kanıtlı rakip: {len(verified_competitors)}, Çelişki: {len(conflicts)}",
        }
    )

    return {
        "estimates": new_estimates or estimates,
        "findings": new_findings or findings,
        "competitors": verified_competitors,
        "limitations": limitations,
        "run_log": run_log,
    }
