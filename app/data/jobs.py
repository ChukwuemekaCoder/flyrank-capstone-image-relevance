from psycopg import Connection

STALE_AFTER = "5 minutes"  # a job still running after this belonged to a worker that crashed


def add_job(conn: Connection, tenant_id: int, kind: str, target_id: int, input_hash: str) -> tuple[int, bool]:
    """Queue a job, unless the same work was queued before. Returns its id and whether it is new."""
    row = conn.execute(
        """
        INSERT INTO jobs (tenant_id, kind, target_id, input_hash) VALUES (%s, %s, %s, %s)
        ON CONFLICT DO NOTHING RETURNING id
        """,
        [tenant_id, kind, target_id, input_hash],
    ).fetchone()
    if row:
        return row["id"], True
    row = conn.execute(
        "SELECT id FROM jobs WHERE kind = %s AND target_id = %s AND input_hash = %s",
        [kind, target_id, input_hash],
    ).fetchone()
    return row["id"], False


def claim_job(conn: Connection) -> dict | None:
    """Take the next ready job. SKIP LOCKED stops two workers taking the same one."""
    return conn.execute(
        """
        UPDATE jobs SET status = 'running', attempts = attempts + 1, started_at = now()
        WHERE id = (
            SELECT id FROM jobs
            WHERE (status = 'queued' AND run_after <= now())
               OR (status = 'running' AND started_at < now() - %s::interval)
            ORDER BY run_after, id
            LIMIT 1
            FOR UPDATE SKIP LOCKED
        )
        RETURNING *
        """,
        [STALE_AFTER],
    ).fetchone()


def finish_job(conn: Connection, job_id: int) -> None:
    conn.execute("UPDATE jobs SET status = 'done', last_error = NULL WHERE id = %s", [job_id])


def retry_job(conn: Connection, job_id: int, error: str, delay_seconds: int) -> None:
    conn.execute(
        """
        UPDATE jobs SET status = 'queued', last_error = %s, run_after = now() + make_interval(secs => %s)
        WHERE id = %s
        """,
        [error, delay_seconds, job_id],
    )


def postpone_job(conn: Connection, job_id: int, reason: str, delay_seconds: int) -> None:
    """Try again later without using up an attempt: nothing was wrong with the job itself."""
    retry_job(conn, job_id, reason, delay_seconds)
    conn.execute("UPDATE jobs SET attempts = attempts - 1 WHERE id = %s", [job_id])


def fail_job(conn: Connection, job_id: int, error: str) -> None:
    conn.execute("UPDATE jobs SET status = 'failed', last_error = %s WHERE id = %s", [error, job_id])


def requeue_failed(conn: Connection, tenant_id: int) -> int:
    """Give every failed job a fresh set of attempts. Returns how many there were."""
    return conn.execute(
        """
        UPDATE jobs SET status = 'queued', attempts = 0, run_after = now()
        WHERE tenant_id = %s AND status = 'failed'
        """,
        [tenant_id],
    ).rowcount


def get_job(conn: Connection, tenant_id: int, job_id: int) -> dict | None:
    return conn.execute(
        """
        SELECT id, kind, target_id, status, attempts, run_after, last_error
        FROM jobs WHERE id = %s AND tenant_id = %s
        """,
        [job_id, tenant_id],
    ).fetchone()


def count_by_status(conn: Connection, tenant_id: int) -> dict[str, int]:
    rows = conn.execute("SELECT status, count(*) AS n FROM jobs WHERE tenant_id = %s GROUP BY status", [tenant_id])
    counts = {row["status"]: row["n"] for row in rows}
    return {status: counts.get(status, 0) for status in ("queued", "running", "done", "failed")}
