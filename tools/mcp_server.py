from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from tools.domain_tools import (
    calculate_cagr,
    fetch_json_with_retry,
    load_ev_charging_fixture,
)

mcp = FastMCP("market-research-mcp")


@mcp.tool()
def get_ev_charging_fixture(
    fixture_name: str = "ev_charging_de.json",
) -> dict[str, Any]:
    """Offline/replay Almanya EV şarj altyapısı fixture verisini ve SHA-256 kaynağını döndürür."""
    return load_ev_charging_fixture(fixture_name=fixture_name)


@mcp.tool()
def compute_cagr_tool(
    start_value: float,
    end_value: float,
    years_diff: int,
) -> dict[str, Any]:
    """CAGR hesaplar. İlk değer <= 0 veya yıl farkı <= 0 ise None döndürür."""
    result = calculate_cagr(
        start_value=start_value,
        end_value=end_value,
        years_diff=years_diff,
    )
    return {
        "metric": "CAGR",
        "start_value": start_value,
        "end_value": end_value,
        "years_diff": years_diff,
        "cagr": result,
    }


@mcp.tool()
def fetch_worldbank_indicator(
    country_code: str = "DEU",
    indicator: str = "NY.GDP.MKTP.CD",
    date_range: str = "2020:2024",
) -> dict[str, Any]:
    """
    World Bank API'den makro gösterge çeker (pazar geliri ile karıştırılmamalıdır).
    Hata durumunda exception yerine kontrollü hata sözlüğü döndürür.
    """
    url = f"https://api.worldbank.org/v2/country/{country_code}/indicator/{indicator}"
    params = {"format": "json", "date": date_range}
    try:
        payload = fetch_json_with_retry(url=url, params=params, timeout_seconds=20.0)
        return {
            "status": "ok",
            "source_url": url,
            "country_code": country_code,
            "indicator": indicator,
            "data": payload[1]
            if isinstance(payload, list) and len(payload) > 1
            else [],
        }
    except Exception as exc:
        return {
            "status": "error",
            "source_url": url,
            "error": str(exc),
            "data": [],
        }


if __name__ == "__main__":
    mcp.run(transport="stdio")
