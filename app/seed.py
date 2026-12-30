"""Create the demo tenant and queue every library image. Safe to repeat. Run with `python -m app.seed`."""

from app.config import load_settings
from app.data import db, tenants
from app.services.library import ingest


def main() -> None:
    settings = load_settings()
    with db.connect(settings.database_url) as conn:
        db.migrate(conn)
        tenant_id = tenants.create_tenant(conn, "Demo", settings.demo_api_key)
        result = ingest(conn, tenant_id, settings.image_dir, settings.vision_model, None)
    print(f"{result['images']} images registered, {result['jobs_added']} new tagging jobs queued")


if __name__ == "__main__":
    main()
