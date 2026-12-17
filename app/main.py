from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.graph import run_research_pipeline
from app.schemas import JobResponse, MarketResearchReport, ResearchRequest

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("market_research_api")

app = FastAPI(
    title="Market Research Agent API",
    version="1.0.0",
    description="LangGraph + MCP tabanlı otonom pazar araştırması servisi",
)

# Bellek içi job deposu (MVP)
JOBS: dict[str, dict[str, Any]] = {}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _execute_job(job_id: str, request_payload: dict[str, Any]) -> None:
    JOBS[job_id]["status"] = "running"
    JOBS[job_id]["updated_at"] = _now_iso()
    start = time.perf_counter()

    try:
        final_state = run_research_pipeline(request_payload)
        report_dict = final_state.get("final_report", {})
        report = MarketResearchReport.model_validate(report_dict)

        JOBS[job_id]["status"] = "done"
        JOBS[job_id]["result"] = report
        JOBS[job_id]["error"] = None
        JOBS[job_id]["updated_at"] = _now_iso()

        duration_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "job_id=%s status=done report_status=%s duration_ms=%.1f",
            job_id,
            report.status,
            duration_ms,
        )
    except Exception as exc:
        JOBS[job_id]["status"] = "failed"
        JOBS[job_id]["result"] = None
        JOBS[job_id]["error"] = str(exc)
        JOBS[job_id]["updated_at"] = _now_iso()
        logger.exception("job_id=%s status=failed error=%s", job_id, exc)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    logger.info(
        "route=%s method=%s status=%d duration_ms=%.1f",
        request.url.path,
        request.method,
        response.status_code,
        duration_ms,
    )
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    """Boş soru veya geçersiz girdi için 400 döndürür."""
    return JSONResponse(
        status_code=400,
        content={"detail": "Geçersiz istek gövdesi", "errors": exc.errors()},
    )


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/research", response_model=JobResponse, status_code=202)
async def start_research(
    payload: ResearchRequest,
    background_tasks: BackgroundTasks,
) -> JobResponse:
    job_id = str(uuid.uuid4())
    now = _now_iso()
    JOBS[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "created_at": now,
        "updated_at": now,
        "result": None,
        "error": None,
    }
    background_tasks.add_task(_execute_job, job_id, payload.model_dump())
    logger.info("job_id=%s status=queued mode=%s", job_id, payload.mode)
    return JobResponse(**JOBS[job_id])


@app.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job(job_id: str) -> JobResponse:
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job bulunamadı: {job_id}")
    return JobResponse(**job)
