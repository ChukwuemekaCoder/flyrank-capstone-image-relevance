from psycopg import Connection


def add_image(conn: Connection, tenant_id: int, file: str, sha256: str) -> int:
    """Register an image. The same bytes for the same tenant always give the same id."""
    conn.execute(
        "INSERT INTO images (tenant_id, file, sha256) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
        [tenant_id, file, sha256],
    )
    return conn.execute(
        "SELECT id FROM images WHERE tenant_id = %s AND sha256 = %s", [tenant_id, sha256]
    ).fetchone()["id"]


def get_file(conn: Connection, tenant_id: int, image_id: int) -> str:
    return conn.execute(
        "SELECT file FROM images WHERE tenant_id = %s AND id = %s", [tenant_id, image_id]
    ).fetchone()["file"]


def set_status(conn: Connection, image_id: int, status: str) -> None:
    conn.execute("UPDATE images SET status = %s WHERE id = %s", [status, image_id])


def save_tags(conn: Connection, image_id: int, model: str, tags: dict) -> None:
    conn.execute(
        """
        INSERT INTO image_tags (image_id, model, subject, category, attributes, caption, confidence)
        VALUES (%(image_id)s, %(model)s, %(subject)s, %(category)s, %(attributes)s, %(caption)s, %(confidence)s)
        ON CONFLICT (image_id, model) DO UPDATE SET
            subject = EXCLUDED.subject, category = EXCLUDED.category, attributes = EXCLUDED.attributes,
            caption = EXCLUDED.caption, confidence = EXCLUDED.confidence
        """,
        {"image_id": image_id, "model": model, **tags},
    )


def list_images(conn: Connection, tenant_id: int, model: str, status: str | None = None) -> list[dict]:
    return conn.execute(
        """
        SELECT i.id, i.file, i.status, t.subject, t.category, t.attributes, t.caption, t.confidence
        FROM images i LEFT JOIN image_tags t ON t.image_id = i.id AND t.model = %(model)s
        WHERE i.tenant_id = %(tenant_id)s AND (%(status)s::text IS NULL OR i.status = %(status)s)
        ORDER BY i.id
        """,
        {"tenant_id": tenant_id, "model": model, "status": status},
    ).fetchall()
