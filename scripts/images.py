"""Download candidate photos from Openverse, to be checked by eye before any join the library.

python3 scripts/images.py

Only public-domain photos (CC0 or Public Domain Mark) are requested, and no API key is needed.
Photos go to data/candidates/ and their sources to data/candidates.csv. Run it again to resume.
"""

import csv
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
FIELDS = ["file", "search", "title", "creator", "license", "page_url", "image_url"]
PER_SEARCH = 12
PAUSE_SECONDS = 1.1  # Openverse allows one anonymous request a second

# The last search should give photos that are hard to classify.
SEARCHES = [
    "red fox", "gray wolf", "dog portrait", "brown bear", "deer buck", "coyote animal",
    "lighthouse", "bicycle", "cup of coffee", "animal silhouette fog",
]


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "image-library-script/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        if error.code == 429:
            wait = error.headers.get("Retry-After", "unknown")
            sys.exit(f"Openverse asked us to slow down. Run this again in {wait} seconds to resume.")
        raise
    finally:
        time.sleep(PAUSE_SECONDS)


def search_photos() -> list[dict[str, str]]:
    rows, seen = [], set()
    for search in SEARCHES:
        query = urllib.parse.urlencode(
            {"q": search, "license": "cc0,pdm", "category": "photograph", "page_size": 20}
        )
        results = json.loads(fetch(f"https://api.openverse.org/v1/images/?{query}"))["results"]
        new = [photo for photo in results if photo["id"] not in seen][:PER_SEARCH]
        for photo in new:
            seen.add(photo["id"])
            rows.append({
                "file": f"candidate_{len(rows) + 1:03}.jpg",
                "search": search,
                "title": photo.get("title") or "",
                "creator": photo.get("creator") or "",
                "license": photo["license"],
                "page_url": photo["foreign_landing_url"],
                "image_url": photo["thumbnail"],
            })
        print(f"{search}: {len(new)}")
    return rows


def main() -> None:
    manifest, folder = DATA / "candidates.csv", DATA / "candidates"
    folder.mkdir(parents=True, exist_ok=True)
    if not manifest.exists():
        rows = search_photos()
        with manifest.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
    with manifest.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    failed = 0
    for row in rows:
        target = folder / row["file"]
        if target.exists():
            continue
        try:
            target.write_bytes(fetch(row["image_url"]))
        except OSError as error:  # one dead photo should not stop the rest
            failed += 1
            print(f"skipped {row['file']}: {error}")
    print(f"{len(rows) - failed} of {len(rows)} photos are in {folder}")


if __name__ == "__main__":
    main()
