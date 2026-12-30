import logging
import time

from psycopg import Connection
from pydantic import ValidationError

from app.config import Settings
from app.data import ai_calls, images, jobs
from app.services.ai import AIError, RateLimited, VisionClient, cost_usd
from app.services.tags import PROMPT, ImageTags

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 4
RETRY_DELAYS = [5, 20, 80]  # seconds before attempts 2, 3 and 4
RATE_LIMIT_DELAY = 60
BUDGET_DELAY = 3600


def run_tagging_job(conn: Connection, job: dict, client: VisionClient, settings: Settings) -> str:
    """Tag one image. Returns 'done', 'retry', 'failed', 'rate_limited' or 'over_budget'."""
    if ai_calls.spent_today(conn, job["tenant_id"]) >= settings.daily_budget_usd:
        jobs.postpone_job(conn, job["id"], "Daily AI budget reached", BUDGET_DELAY)
        log.warning("Daily AI budget reached: job %s postponed", job["id"])
        return "over_budget"

    try:
        image = (settings.image_dir / images.get_file(conn, job["tenant_id"], job["target_id"])).read_bytes()
        tags = ask_for_tags(conn, job, client, image, settings.vision_model)
    except RateLimited as error:
        jobs.postpone_job(conn, job["id"], str(error), RATE_LIMIT_DELAY)
        return "rate_limited"
    except (AIError, ValidationError, OSError) as error:
        return retry_or_fail(conn, job, describe_error(error))

    status = "accepted" if tags.confidence >= settings.min_confidence else "flagged"
    with conn.transaction():
        images.save_tags(conn, job["target_id"], settings.vision_model, tags.model_dump())
        images.set_status(conn, job["target_id"], status)
        jobs.finish_job(conn, job["id"])
    return "done"


def ask_for_tags(conn: Connection, job: dict, client: VisionClient, image: bytes, model: str) -> ImageTags:
    """Call the model once and validate the answer. The call is logged whatever happens."""
    outcome, input_tokens, output_tokens = "error", 0, 0
    started = time.monotonic()
    latency_ms = 0
    try:
        reply = client.describe(image, PROMPT, ImageTags.model_json_schema())
        latency_ms = round((time.monotonic() - started) * 1000)
        input_tokens, output_tokens = reply.input_tokens, reply.output_tokens
        outcome = "invalid"
        tags = ImageTags.model_validate_json(reply.text)
        outcome = "ok"
        return tags
    except RateLimited:
        outcome = "rate_limited"
        raise
    finally:
        ai_calls.record_call(conn, job, "tag_image", {
            "model": model,
            "outcome": outcome,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "cost_usd": cost_usd(model, input_tokens, output_tokens),
            "latency_ms": latency_ms or round((time.monotonic() - started) * 1000),
        })


def retry_or_fail(conn: Connection, job: dict, error: str) -> str:
    if job["attempts"] < MAX_ATTEMPTS:
        jobs.retry_job(conn, job["id"], error, RETRY_DELAYS[job["attempts"] - 1])
        log.warning("Job %s attempt %s failed, will retry: %s", job["id"], job["attempts"], error)
        return "retry"
    with conn.transaction():
        jobs.fail_job(conn, job["id"], error)
        images.set_status(conn, job["target_id"], "failed")
    log.error("ALERT: job %s failed after %s attempts: %s", job["id"], job["attempts"], error)
    return "failed"


def describe_error(error: Exception) -> str:
    if isinstance(error, ValidationError):
        problems = [f"{'.'.join(map(str, e['loc'])) or 'answer'}: {e['msg']}" for e in error.errors()]
        return "Invalid model answer: " + "; ".join(problems)
    return str(error)
