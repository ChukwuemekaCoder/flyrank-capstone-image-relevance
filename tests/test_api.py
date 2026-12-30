import pytest
from conftest import GOOD_TAGS, FakeVision
from fastapi.testclient import TestClient

from app.config import load_settings
from app.data import jobs, tenants
from app.main import app
from app.services.tagging import run_tagging_job


@pytest.fixture
def api(conn, tenant, settings):
    app.dependency_overrides[load_settings] = lambda: settings
    yield TestClient(app, headers={"X-API-Key": "test-key"})
    app.dependency_overrides.clear()


def test_ingest_queues_jobs_and_progress_shows_them(api):
    response = api.post("/images/ingest")
    assert response.status_code == 202
    assert response.json()["jobs_added"] == 2
    assert api.get("/jobs").json() == {"queued": 2, "running": 0, "done": 0, "failed": 0}
    job_id = response.json()["job_ids"][0]
    assert api.get(f"/jobs/{job_id}").json()["status"] == "queued"


def test_tags_and_costs_can_be_read_back(api, conn, settings):
    api.post("/images/ingest", json={"files": ["one.jpg"]})
    run_tagging_job(conn, jobs.claim_job(conn), FakeVision(GOOD_TAGS), settings)
    [image] = api.get("/images", params={"status": "accepted"}).json()
    assert image["subject"] == "red fox"
    costs = api.get("/costs").json()
    assert costs["total"] == {"calls": 1, "cost_usd": pytest.approx(0.00055)}
    assert len(costs["calls"]) == 1


def test_retry_failed_requeues_only_failed_jobs(api, conn):
    job_id = api.post("/images/ingest").json()["job_ids"][0]
    jobs.fail_job(conn, job_id, "broken")
    assert api.post("/jobs/retry-failed").json() == {"requeued": 1}
    assert api.get("/jobs").json()["queued"] == 2


@pytest.mark.parametrize(
    ("method", "path", "body", "status"),
    [
        ("POST", "/images/ingest", {"files": ["../.env"]}, 422),
        ("POST", "/images/ingest", {"files": []}, 422),
        ("POST", "/images/ingest", {"file": "one.jpg"}, 422),
        ("GET", "/images?status=lost", None, 422),
        ("GET", "/jobs/abc", None, 422),
        ("GET", "/jobs/99999999999999999999", None, 422),
        ("GET", "/jobs/999", None, 404),
        ("GET", "/costs?limit=0", None, 422),
    ],
)
def test_bad_requests_get_a_clear_4xx(api, method, path, body, status):
    assert api.request(method, path, json=body).status_code == status


def test_a_key_is_required_and_checked(api):
    assert api.get("/images", headers={"X-API-Key": "wrong"}).status_code == 401
    del api.headers["X-API-Key"]
    assert api.get("/images").status_code == 422


def test_one_tenant_cannot_see_another(api, conn):
    job_id = api.post("/images/ingest").json()["job_ids"][0]
    jobs.fail_job(conn, job_id, "broken")
    tenants.create_tenant(conn, "Other", "other-key")
    other = {"X-API-Key": "other-key"}
    assert api.get("/images", headers=other).json() == []
    assert api.get("/costs", headers=other).json()["total"]["calls"] == 0
    assert api.get(f"/jobs/{job_id}", headers=other).status_code == 404
    assert api.post("/jobs/retry-failed", headers=other).json() == {"requeued": 0}
