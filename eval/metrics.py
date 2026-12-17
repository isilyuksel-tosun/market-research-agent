from __future__ import annotations

from typing import Iterable


def numerical_match(
    actual: float | None,
    expected: float | None,
    rel_tol: float = 0.001,
    abs_tol: float = 1e-6,
) -> bool:
    """
    Göreli tolerans %0,1 (0.001); sıfır/null için açık mutlak tolerans.
    """
    if expected is None:
        return actual is None
    if actual is None:
        return False
    if expected == 0:
        return abs(actual - expected) <= abs_tol
    return abs(actual - expected) / abs(expected) <= rel_tol


def compute_recall(found: Iterable[str], expected: Iterable[str]) -> float:
    expected_set = {x.strip().lower() for x in expected if x}
    if not expected_set:
        return 1.0
    found_set = {x.strip().lower() for x in found if x}
    return len(found_set & expected_set) / len(expected_set)


def compute_sourced_claim_ratio(
    findings: list[dict],
    valid_source_ids: set[str],
) -> tuple[float, int]:
    """
    (kaynaklı_iddia_oranı, kaynaksız_iddia_sayısı) döndürür.
    """
    if not findings:
        return (1.0, 0)
    sourced = 0
    unsupported = 0
    for f in findings:
        src_ids = set(f.get("source_ids", []))
        if src_ids and src_ids.issubset(valid_source_ids):
            sourced += 1
        else:
            unsupported += 1
    return (sourced / len(findings), unsupported)
