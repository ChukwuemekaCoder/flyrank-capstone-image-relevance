"""Print measured results of the tagging run, for METRICS.md. Run with `python -m app.report`."""

import csv

from app.config import load_settings
from app.data import db, images, tenants

CALLS = """
    SELECT count(*) AS calls,
           count(*) FILTER (WHERE outcome = 'invalid') AS invalid,
           count(*) FILTER (WHERE outcome = 'error') AS errors,
           count(*) FILTER (WHERE outcome = 'rate_limited') AS rate_limited,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY latency_ms) FILTER (WHERE outcome = 'ok') AS median_ms,
           coalesce(sum(cost_usd), 0) AS cost
    FROM ai_calls WHERE tenant_id = %s AND model = %s AND purpose = 'tag_image'
"""
VALID_FIRST_TIME = """
    SELECT count(*) AS answered, count(*) FILTER (WHERE outcome = 'ok') AS valid
    FROM (SELECT DISTINCT ON (job_id) outcome FROM ai_calls
          WHERE tenant_id = %s AND model = %s AND purpose = 'tag_image' AND outcome IN ('ok', 'invalid')
          ORDER BY job_id, id) AS first_answers
"""


def main() -> None:
    settings = load_settings()
    with db.connect(settings.database_url) as conn:
        tenant_id = tenants.find_tenant(conn, settings.demo_api_key)
        rows = images.list_images(conn, tenant_id, settings.vision_model)
        calls = conn.execute(CALLS, [tenant_id, settings.vision_model]).fetchone()
        first = conn.execute(VALID_FIRST_TIME, [tenant_id, settings.vision_model]).fetchone()

    count = {status: sum(row["status"] == status for row in rows) for status in ("accepted", "flagged", "failed", "pending")}
    tagged = [row for row in rows if row["subject"]]
    print(f"Model: {settings.vision_model}")
    print(f"Images: {len(rows)} ({', '.join(f'{n} {status}' for status, n in count.items())})")
    print(f"Valid on the first answer: {first['valid']} of {first['answered']}")
    print(f"Calls: {calls['calls']} ({calls['invalid']} invalid, {calls['errors']} errors, {calls['rate_limited']} rate limited)")
    if not tagged:
        return
    print(f"Median time per successful call: {calls['median_ms'] / 1000:.1f} s")
    print(f"Paid-tier cost: ${calls['cost']:.5f} total, ${calls['cost'] / len(tagged):.6f} per tagged image")

    with (settings.image_dir.parent / "images.csv").open(newline="", encoding="utf-8") as file:
        labels = {row["file"]: row["subject"] for row in csv.DictReader(file)}
    # "deer" counts as found in "white-tailed deer". Every difference is printed, to be judged by eye.
    different = [row for row in tagged if labels[row["file"]] not in row["subject"].lower()]
    print(f"Subject contains the label: {len(tagged) - len(different)} of {len(tagged)}")
    for row in different:
        print(f"  {row['file']}: label {labels[row['file']]!r}, model {row['subject']!r}, {row['status']}, confidence {row['confidence']:.2f}")
    print("Flagged:")
    for row in tagged:
        if row["status"] == "flagged":
            print(f"  {row['file']}: {row['subject']!r}, confidence {row['confidence']:.2f}")


if __name__ == "__main__":
    main()
