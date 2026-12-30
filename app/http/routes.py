from collections.abc import Iterator
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Path, Query
from psycopg import Connection
from pydantic import BaseModel, ConfigDict, Field

from app.config import Settings, load_settings
from app.data import ai_calls, db, images, jobs, tenants
from app.services import library

router = APIRouter()


def get_connection(settings: Annotated[Settings, Depends(load_settings)]) -> Iterator[Connection]:
    with db.connect(settings.database_url) as conn:
        yield conn


Config = Annotated[Settings, Depends(load_settings)]
Database = Annotated[Connection, Depends(get_connection)]


def current_tenant(conn: Database, x_api_key: Annotated[str, Header()]) -> int:
    tenant_id = tenants.find_tenant(conn, x_api_key)
    if tenant_id is None:
        raise HTTPException(401, "Unknown API key")
    return tenant_id


Tenant = Annotated[int, Depends(current_tenant)]
RowId = Annotated[int, Path(ge=1, le=2**63 - 1)]


class IngestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    files: list[str] | None = Field(default=None, min_length=1, max_length=500)


@router.post("/images/ingest", status_code=202)
def ingest_images(conn: Database, tenant_id: Tenant, settings: Config, request: IngestRequest | None = None) -> dict:
    files = request.files if request else None
    try:
        return library.ingest(conn, tenant_id, settings.image_dir, settings.vision_model, files)
    except library.UnknownFile as error:
        raise HTTPException(422, str(error)) from error


@router.get("/images")
def list_images(
    conn: Database,
    tenant_id: Tenant,
    settings: Config,
    status: Literal["pending", "accepted", "flagged", "failed"] | None = None,
) -> list[dict]:
    return images.list_images(conn, tenant_id, settings.vision_model, status)


@router.get("/jobs")
def job_progress(conn: Database, tenant_id: Tenant) -> dict[str, int]:
    return jobs.count_by_status(conn, tenant_id)


@router.get("/jobs/{job_id}")
def get_job(conn: Database, tenant_id: Tenant, job_id: RowId) -> dict:
    job = jobs.get_job(conn, tenant_id, job_id)
    if job is None:
        raise HTTPException(404, "No such job")
    return job


@router.post("/jobs/retry-failed", status_code=202)
def retry_failed_jobs(conn: Database, tenant_id: Tenant) -> dict[str, int]:
    return {"requeued": jobs.requeue_failed(conn, tenant_id)}


@router.get("/costs")
def get_costs(
    conn: Database, tenant_id: Tenant, settings: Config, limit: Annotated[int, Query(ge=1, le=1000)] = 100
) -> dict:
    return {
        "total": ai_calls.totals(conn, tenant_id),
        "spent_today_usd": ai_calls.spent_today(conn, tenant_id),
        "daily_budget_usd": settings.daily_budget_usd,
        "calls": ai_calls.list_calls(conn, tenant_id, limit),
    }
