import hashlib

from psycopg import Connection


def hash_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode()).hexdigest()


def find_tenant(conn: Connection, api_key: str) -> int | None:
    row = conn.execute("SELECT id FROM tenants WHERE api_key_hash = %s", [hash_key(api_key)]).fetchone()
    return row["id"] if row else None


def create_tenant(conn: Connection, name: str, api_key: str) -> int:
    """Create the tenant, or return the existing one that has this key."""
    conn.execute(
        "INSERT INTO tenants (name, api_key_hash) VALUES (%s, %s) ON CONFLICT DO NOTHING",
        [name, hash_key(api_key)],
    )
    return find_tenant(conn, api_key)
