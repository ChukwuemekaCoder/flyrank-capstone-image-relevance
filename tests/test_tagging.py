import dataclasses
import logging

import pytest
from conftest import GOOD_TAGS, FakeVision

from app.data import ai_calls, db, images, jobs
from app.services.ai import AIError, RateLimited
from app.services.library import ingest
from app.services.tagging import run_tagging_job


@pytest.fixture
def job(conn, tenant, settings):
    ingest(conn, tenant, settings.image_dir, settings.vision_model, ["one.jpg"])
    return jobs.claim_job(conn)


def claim_now(conn):
    """Claim the next job without waiting for its retry delay."""
    conn.execute("UPDATE jobs SET run_after = now()")
    return jobs.claim_job(conn)


def only_image(conn, tenant, settings):
    [image] = images.list_images(conn, tenant, settings.vision_model)
    return image


def outcomes(conn, tenant):
    return [call["outcome"] for call in reversed(ai_calls.list_calls(conn, tenant, 100))]


def test_good_tags_are_saved_and_the_cost_is_recorded(conn, tenant, settings, job):
    assert run_tagging_job(conn, job, FakeVision(GOOD_TAGS), settings) == "done"
    image = only_image(conn, tenant, settings)
    assert (image["status"], image["subject"]) == ("accepted", "red fox")
    [call] = ai_calls.list_calls(conn, tenant, 100)
    assert call["job_id"] == job["id"]
    # 1000 input tokens at $0.30 per million, plus 100 output tokens at $2.50 per million
    assert call["cost_usd"] == pytest.approx(0.00055)


def test_low_confidence_is_flagged(conn, tenant, settings, job):
    run_tagging_job(conn, job, FakeVision(GOOD_TAGS | {"confidence": 0.69}), settings)
    assert only_image(conn, tenant, settings)["status"] == "flagged"


def test_an_invalid_answer_is_never_saved_and_is_retried(conn, tenant, settings, job):
    client = FakeVision("not json", GOOD_TAGS)
    assert run_tagging_job(conn, job, client, settings) == "retry"
    assert only_image(conn, tenant, settings)["subject"] is None
    assert jobs.claim_job(conn) is None, "the retry has to wait"
    assert run_tagging_job(conn, claim_now(conn), client, settings) == "done"
    assert outcomes(conn, tenant) == ["invalid", "ok"]


def test_a_job_fails_with_an_alert_after_four_attempts(conn, tenant, settings, job, caplog):
    client = FakeVision(*[AIError("Gemini returned 500: broken")] * 4)
    results = [run_tagging_job(conn, job, client, settings)]
    for _ in range(3):
        results.append(run_tagging_job(conn, claim_now(conn), client, settings))
    assert results == ["retry", "retry", "retry", "failed"]
    assert only_image(conn, tenant, settings)["status"] == "failed"
    assert "Gemini returned 500" in jobs.get_job(conn, tenant, job["id"])["last_error"]
    [alert] = [record for record in caplog.records if record.levelno == logging.ERROR]
    assert alert.getMessage().startswith("ALERT")


def test_a_rate_limit_waits_without_using_an_attempt(conn, tenant, settings, job):
    assert run_tagging_job(conn, job, FakeVision(RateLimited("slow down")), settings) == "rate_limited"
    assert jobs.get_job(conn, tenant, job["id"])["attempts"] == 0
    assert outcomes(conn, tenant) == ["rate_limited"]


def test_no_call_is_made_once_the_daily_budget_is_spent(conn, tenant, settings, job):
    no_budget = dataclasses.replace(settings, daily_budget_usd=0)
    assert run_tagging_job(conn, job, FakeVision(), no_budget) == "over_budget"
    assert outcomes(conn, tenant) == []


def test_a_job_left_by_a_crashed_worker_is_taken_again(conn, job):
    assert jobs.claim_job(conn) is None
    conn.execute("UPDATE jobs SET started_at = now() - interval '6 minutes'")
    assert jobs.claim_job(conn)["id"] == job["id"]


def test_two_workers_never_take_the_same_job(conn, tenant, settings):
    ingest(conn, tenant, settings.image_dir, settings.vision_model, None)
    with db.connect(settings.database_url) as other, conn.transaction():
        first = jobs.claim_job(conn)  # still locked: this transaction has not finished
        second = jobs.claim_job(other)
    assert first["id"] != second["id"]


def test_ingesting_twice_queues_the_work_once(conn, tenant, settings):
    first = ingest(conn, tenant, settings.image_dir, settings.vision_model, None)
    second = ingest(conn, tenant, settings.image_dir, settings.vision_model, None)
    assert (first["jobs_added"], second["jobs_added"]) == (2, 0)
    assert first["job_ids"] == second["job_ids"]


def test_migrations_can_run_twice(conn):
    db.migrate(conn)
