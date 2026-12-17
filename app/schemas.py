from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


StatusType = Literal["complete", "partial", "blocked"]
ModeType = Literal["live", "offline", "mock"]
JobStatusType = Literal["queued", "running", "done", "failed"]


# ---------------------------------------------------------------------------
# FastAPI Girdi / Çıktı Şemaları
# ---------------------------------------------------------------------------


class ResearchRequest(BaseModel):
    question: str = Field(..., description="Kullanıcının pazar araştırması sorusu")
    product_or_sector: str | None = Field(
        default=None, description="Ürün veya sektör adı"
    )
    country: str | None = Field(
        default=None, description="Ülke adı veya ISO-2 kodu (ör. DE)"
    )
    period: str | None = Field(
        default=None, description="Dönem aralığı (ör. 2019-2024)"
    )
    unit: str | None = Field(default=None, description="Ölçüm birimi (ör. EUR, count)")
    purpose: str | None = Field(default=None, description="Araştırma amacı")
    sector_code: str | None = Field(
        default=None, description="Varsa NACE veya sektör kodu"
    )
    target_customer: str | None = Field(
        default=None, description="Varsa hedef müşteri segmenti"
    )
    mode: ModeType = Field(default="offline", description="live | offline | mock")

    @field_validator("question")
    @classmethod
    def validate_question_not_empty(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("question alanı boş olamaz.")
        return cleaned


class JobResponse(BaseModel):
    job_id: str
    status: JobStatusType
    created_at: str
    updated_at: str
    result: MarketResearchReport | None = None
    error: str | None = None


# ---------------------------------------------------------------------------
# Ortak ve Alana Özgü (MR) Veri Sözleşmesi Şemaları
# ---------------------------------------------------------------------------


class SourceRecord(BaseModel):
    id: str = Field(..., description="Benzersiz kaynak kimliği (ör. SRC-001)")
    title: str
    url: str
    retrieved_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    locator: str = Field(
        ..., description="Veri seti kodu, tablo, sayfa veya dosya yolu"
    )
    snapshot_hash: str = Field(..., description="İçerik bütünlüğü için SHA-256 özeti")
    is_synthetic: bool = Field(
        default=False,
        description="True ise sentetik fixture; False ise gerçek kaynak/snapshot",
    )


class Observation(BaseModel):
    indicator: str
    dataset_id: str
    geo: str
    unit: str
    period: str
    value: float | int | None
    source_id: str
    is_proxy: bool = Field(
        default=False,
        description="Pazar geliri yerine vekil gösterge (ör. adet) ise True",
    )


class Estimate(BaseModel):
    metric: str = Field(..., description="Ör. CAGR, TAM, SAM, SOM")
    method: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    assumptions: list[str] = Field(default_factory=list)
    value: float | None = None
    range: tuple[float, float] | None = None
    source_ids: list[str] = Field(default_factory=list)


class Competitor(BaseModel):
    name: str
    market_evidence: str
    geography: str | None = None
    product_focus: str | None = None
    source_id: str


class ConflictRecord(BaseModel):
    indicator: str
    description: str
    source_ids: list[str] = Field(default_factory=list)
    resolution: str = Field(
        default="Ayrı seriler olarak korundu; birleştirme yapılmadı."
    )


class Finding(BaseModel):
    id: str
    claim: str
    source_ids: list[str] = Field(default_factory=list)
    calculation_trace: str | None = None
    confidence: Literal["high", "medium", "low"] = "medium"


class RunLogEntry(BaseModel):
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    step: str
    round_number: int = 1
    action: str
    status: Literal["ok", "warning", "error"] = "ok"
    details: str | None = None


class PlannerPlan(BaseModel):
    market_scope: str | None = None
    country: str | None = None
    period: str | None = None
    unit: str | None = None
    missing_scope_fields: list[str] = Field(default_factory=list)
    sub_tasks: list[str] = Field(default_factory=list)
    required_tools: list[str] = Field(default_factory=list)
    round_goal: str = "İlk veri toplama ve kapsam doğrulama"


class EvaluationResult(BaseModel):
    passed: bool
    issues: list[str] = Field(default_factory=list)
    recommendation: Literal["proceed", "retry", "stop_partial"] = "proceed"
    checked_claims: int = 0
    sourced_claims: int = 0
    unsupported_claims: int = 0


class MarketResearchReport(BaseModel):
    request: ResearchRequest
    as_of: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).date().isoformat()
    )
    status: StatusType = "partial"
    mode: ModeType = "offline"
    market_definition: str = ""
    sources: list[SourceRecord] = Field(default_factory=list)
    observations: list[Observation] = Field(default_factory=list)
    estimates: list[Estimate] = Field(default_factory=list)
    competitors: list[Competitor] = Field(default_factory=list)
    conflicts: list[ConflictRecord] = Field(default_factory=list)
    findings: list[Finding] = Field(default_factory=list)
    opportunities: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    run_log: list[RunLogEntry] = Field(default_factory=list)
    markdown_report: str = ""


# Forward reference güncellemesi (JobResponse.result için)
JobResponse.model_rebuild()
