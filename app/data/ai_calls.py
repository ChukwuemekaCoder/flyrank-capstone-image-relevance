from psycopg import Connection


def record_call(conn: Connection, job: dict, purpose: str, call: dict) -> None:
    conn.execute(
        """
        INSERT INTO ai_calls
            (tenant_id, job_id, purpose, model, outcome, input_tokens, output_tokens, cost_usd, latency_ms)
        VALUES (%(tenant_id)s, %(job_id)s, %(purpose)s, %(model)s, %(outcome)s,
                %(input_tokens)s, %(output_tokens)s, %(cost_usd)s, %(latency_ms)s)
        """,
        {"tenant_id": job["tenant_id"], "job_id": job["id"], "purpose": purpose, **call},
    )


def spent_today(conn: Connection, tenant_id: int) -> float:
    row = conn.execute(
        """
        SELECT coalesce(sum(cost_usd), 0) AS total FROM ai_calls
        WHERE tenant_id = %s AND created_at >= date_trunc('day', now(), 'UTC')
        """,
        [tenant_id],
    ).fetchone()
    return float(row["total"])


def list_calls(conn: Connection, tenant_id: int, limit: int) -> list[dict]:
    return conn.execute(
        """
        SELECT id, job_id, purpose, model, outcome, input_tokens, output_tokens,
               cost_usd::float AS cost_usd, latency_ms, created_at
        FROM ai_calls WHERE tenant_id = %s ORDER BY id DESC LIMIT %s
        """,
        [tenant_id, limit],
    ).fetchall()


def totals(conn: Connection, tenant_id: int) -> dict:
    return conn.execute(
        """
        SELECT count(*) AS calls, coalesce(sum(cost_usd), 0)::float AS cost_usd
        FROM ai_calls WHERE tenant_id = %s
        """,
        [tenant_id],
    ).fetchone()
