from pathlib import Path

import psycopg
from psycopg.rows import dict_row

MIGRATIONS = Path(__file__).parent / "migrations"


def connect(database_url: str) -> psycopg.Connection:
    # autocommit: each statement saves on its own, and related ones are grouped with conn.transaction()
    return psycopg.connect(database_url, autocommit=True, row_factory=dict_row, connect_timeout=5)


def migrate(conn: psycopg.Connection) -> None:
    """Apply each migration file once, in name order."""
    with conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(1)")  # two processes starting together take turns
        conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY)")
        applied = {row["name"] for row in conn.execute("SELECT name FROM schema_migrations")}
        for file in sorted(MIGRATIONS.glob("*.sql")):
            if file.name not in applied:
                conn.execute(file.read_text())
                conn.execute("INSERT INTO schema_migrations VALUES (%s)", [file.name])
