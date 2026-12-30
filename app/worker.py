"""Background worker: takes queued jobs one at a time. Run with `python -m app.worker`."""

import logging
import sys
import time

from app.config import load_settings
from app.data import db, jobs
from app.services.ai import PRICES, GeminiVision
from app.services.tagging import RATE_LIMIT_DELAY, run_tagging_job

log = logging.getLogger("worker")


def main() -> None:
    logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s")
    log.setLevel(logging.INFO)  # only our own progress, not every library's
    settings = load_settings()
    if settings.gemini_api_key in ("", "your-key-here"):
        sys.exit("GEMINI_API_KEY is missing. Add it to .env and start again.")
    if settings.vision_model not in PRICES:
        sys.exit(f"No price is recorded for {settings.vision_model}. Add it to PRICES in app/services/ai.py.")

    client = GeminiVision(settings.gemini_api_key, settings.vision_model)
    log.info("Worker started with %s", settings.vision_model)
    with db.connect(settings.database_url) as conn:
        while True:
            job = jobs.claim_job(conn)
            if job is None:
                time.sleep(2)
                continue
            result = run_tagging_job(conn, job, client, settings)
            log.info("Job %s: %s", job["id"], result)
            time.sleep(RATE_LIMIT_DELAY if result == "rate_limited" else settings.seconds_between_calls)


if __name__ == "__main__":
    main()
