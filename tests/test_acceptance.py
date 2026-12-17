from __future__ import annotations

from pathlib import Path

from app.graph import run_research_pipeline
from tools.domain_tools import calculate_cagr, split_compatible_series


def test_t01_ambiguous_scope_flagged():
    state = run_research_pipeline(
        {"question": "Bu sektör büyür mü?", "mode": "offline"}
    )
    missing = state["plan"]["missing_scope_fields"]
    assert "product_or_sector" in missing
    assert "country" in missing


def test_t02_incompatible_units_not_merged():
    obs = [
        {
            "indicator": "ev_points",
            "geo": "DE",
            "unit": "count",
            "period": "2023",
            "value": 100,
        },
        {
            "indicator": "ev_points",
            "geo": "DE",
            "unit": "EUR",
            "period": "2023",
            "value": 50000,
        },
    ]
    grouped = split_compatible_series(obs)
    assert len(grouped) == 2


def test_t03_cagr_calculation_and_zero_start():
    assert calculate_cagr(100, 121, 2) == 0.1
    assert calculate_cagr(0, 100, 2) is None


def test_t04_conflicts_and_competitors_evidenced():
    state = run_research_pipeline(
        {
            "question": "Almanya EV şarj altyapısı çelişki ve rakipler",
            "country": "DE",
            "period": "2020-2024",
            "unit": "count",
            "mode": "offline",
        }
    )
    assert len(state["conflicts"]) >= 1
    assert all(
        c.get("source_id") and c.get("market_evidence") for c in state["competitors"]
    )


def test_t05_proxy_count_not_presented_as_revenue():
    state = run_research_pipeline(
        {
            "question": "Almanya EV şarj pazarı geliri nedir?",
            "country": "DE",
            "period": "2020-2024",
            "unit": "EUR",
            "mode": "offline",
        }
    )
    assert any("vekil gösterge" in lim.lower() for lim in state["limitations"])
    assert state["status"] == "partial"


def test_t06_full_pipeline_produces_report_and_csv():
    state = run_research_pipeline(
        {
            "question": "Almanya elektrikli araç şarj altyapısı pazarı 2020-2024",
            "product_or_sector": "Elektrikli araç şarj altyapısı",
            "country": "DE",
            "period": "2020-2024",
            "unit": "count",
            "mode": "offline",
        }
    )
    assert state["final_report"]["sources"]
    assert state["final_report"]["markdown_report"].startswith(
        "# Market Research Report"
    )
    csv_path = Path(__file__).resolve().parent.parent / "outputs" / "observations.csv"
    assert csv_path.exists()
