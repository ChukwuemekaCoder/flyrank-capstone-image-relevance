import hashlib
from pathlib import Path

from psycopg import Connection

from app.data import images, jobs


class UnknownFile(ValueError):
    pass


def ingest(conn: Connection, tenant_id: int, image_dir: Path, model: str, files: list[str] | None) -> dict:
    """Register library images and queue one tagging job for each. Repeating it adds nothing."""
    available = {path.name: path for path in sorted(image_dir.glob("*.jpg"))}
    wanted = list(available) if files is None else files
    unknown = [name for name in wanted if name not in available]
    if unknown:
        raise UnknownFile(f"Not in the image library: {', '.join(unknown)}")

    job_ids, added = [], 0
    with conn.transaction():
        for name in wanted:
            sha256 = hashlib.sha256(available[name].read_bytes()).hexdigest()
            image_id = images.add_image(conn, tenant_id, name, sha256)
            job_id, is_new = jobs.add_job(conn, tenant_id, "tag_image", image_id, f"{sha256}:{model}")
            job_ids.append(job_id)
            added += is_new
    return {"images": len(wanted), "jobs_added": added, "job_ids": job_ids}
