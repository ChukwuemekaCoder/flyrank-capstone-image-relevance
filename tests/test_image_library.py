import csv
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"


def test_every_image_is_listed_with_a_public_domain_license():
    rows = list(csv.DictReader((DATA / "images.csv").open(encoding="utf-8")))
    assert {row["file"] for row in rows} == {path.name for path in (DATA / "images").iterdir()}
    assert len(rows) == 54
    assert len({row["subject"] for row in rows}) == 12
    assert {row["license"] for row in rows} <= {"cc0", "pdm"}
    assert all(row["title"].strip() and row["creator"].strip() and row["subject"].strip() and row["page_url"].startswith("https://") for row in rows)
