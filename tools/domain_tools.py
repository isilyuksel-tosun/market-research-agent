from __future__ import annotations

import csv
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx


PROJECT_ROOT = Path(__file__).resolve().parent.parent
FIXTURES_DIR = PROJECT_ROOT / "fixtures"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"


def compute_sha256(content: str | bytes) -> str:
    data = content.encode("utf-8") if isinstance(content, str) else content
    return hashlib.sha256(data).hexdigest()


def load_ev_charging_fixture(
    fixture_name: str = "ev_charging_de.json",
) -> dict[str, Any]:
    """Offline/replay fixture verisini ve SHA-256 kaynağını döndürür."""
    path = FIXTURES_DIR / fixture_name
    if not path.exists():
        raise FileNotFoundError(f"Fixture bulunamadı: {path}")

    raw_text = path.read_text(encoding="utf-8")
    payload = json.loads(raw_text)
    meta = payload.get("dataset_meta", {})

    source = {
        "id": "SRC-001",
        "title": meta.get("title", fixture_name),
        "url": meta.get("url", ""),
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "locator": meta.get("locator", f"fixtures/{fixture_name}"),
        "snapshot_hash": compute_sha256(raw_text),
        "is_synthetic": bool(meta.get("is_synthetic", True)),
    }

    observations = [
        {**obs, "source_id": source["id"]} for obs in payload.get("observations", [])
    ]
    competitors = [
        {**comp, "source_id": source["id"]} for comp in payload.get("competitors", [])
    ]
    conflicts = [
        {**conf, "source_ids": [source["id"]]} for conf in payload.get("conflicts", [])
    ]

    return {
        "source": source,
        "observations": observations,
        "competitors": competitors,
        "conflicts": conflicts,
    }


def fetch_json_with_retry(
    url: str,
    params: dict[str, Any] | None = None,
    timeout_seconds: float = 20.0,
    max_retries: int = 2,
) -> dict[str, Any]:
    """429/5xx için sınırlı geri çekilmeli, zaman aşımlı GET isteği."""
    last_error: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            with httpx.Client(timeout=timeout_seconds) as client:
                response = client.get(url, params=params)
            if response.status_code in {429, 500, 502, 503, 504}:
                if attempt < max_retries:
                    time.sleep(1.5 * (attempt + 1))
                    continue
            response.raise_for_status()
            return response.json()
        except Exception as exc:
            last_error = exc
            if attempt < max_retries:
                time.sleep(1.0 * (attempt + 1))
                continue
    raise RuntimeError(f"Dış istek başarısız ({url}): {last_error}")


def calculate_cagr(
    start_value: float | int | None,
    end_value: float | int | None,
    years_diff: int,
) -> float | None:
    """
    CAGR = (end / start) ** (1 / years_diff) - 1
    İlk değer sıfır/negatifse veya yıl farkı <= 0 ise None döndürür.
    """
    if start_value is None or end_value is None:
        return None
    if years_diff <= 0:
        return None
    if start_value <= 0 or end_value < 0:
        return None
    return round((float(end_value) / float(start_value)) ** (1.0 / years_diff) - 1.0, 6)


def split_compatible_series(
    observations: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    """
    Farklı indicator / geo / unit kombinasyonlarını ayrı serilerde tutar;
    uyumsuz verileri asla birleştirmez (MR-03).
    """
    grouped: dict[str, list[dict[str, Any]]] = {}
    for obs in observations:
        key = f"{obs.get('indicator', 'unknown')}|{obs.get('geo', 'unknown')}|{obs.get('unit', 'unknown')}"
        grouped.setdefault(key, []).append(obs)
    for key in grouped:
        grouped[key] = sorted(grouped[key], key=lambda x: str(x.get("period", "")))
    return grouped


def is_revenue_unit(unit: str) -> bool:
    normalized = unit.strip().lower()
    return normalized in {"eur", "usd", "try", "gbp", "eur_million", "usd_million"}


def export_observations_csv(
    observations: list[dict[str, Any]],
    filename: str = "observations.csv",
) -> str:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUTS_DIR / filename
    fieldnames = [
        "indicator",
        "dataset_id",
        "geo",
        "unit",
        "period",
        "value",
        "source_id",
        "is_proxy",
    ]
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for obs in observations:
            writer.writerow({k: obs.get(k) for k in fieldnames})
    return str(out_path)
