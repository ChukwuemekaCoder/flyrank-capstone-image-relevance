"""Build or download the image library, using photos from Pexels.

python3 scripts/images.py pick      search Pexels, write data/images.csv and download (needs a key)
python3 scripts/images.py download  download the photos listed in data/images.csv (no key needed)
"""

import csv
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "images.csv"
IMAGE_DIR = ROOT / "data" / "images"
FIELDS = ["file", "search", "photographer", "page_url", "image_url"]

# Search term -> number of photos. The last one should give images that are hard to classify.
SEARCHES = {
    "red fox": 8,
    "gray wolf": 7,
    "dog": 7,
    "brown bear": 7,
    "deer": 7,
    "coyote": 4,
    "lighthouse": 4,
    "bicycle": 4,
    "cup of coffee": 4,
    "animal silhouette fog": 4,
}


def fetch(url: str, headers: dict[str, str] | None = None) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "image-library-script/1.0", **(headers or {})})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def read_key() -> str:
    """Take the key from the environment, or from the PEXELS_API_KEY line in .env."""
    key = os.environ.get("PEXELS_API_KEY", "")
    env_file = ROOT / ".env"
    if not key and env_file.exists():
        for line in env_file.read_text().splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "PEXELS_API_KEY":
                key = value.strip().strip("\"'")
    if not key or key == "your-key-here":
        sys.exit("Add your free Pexels key to .env as PEXELS_API_KEY=...")
    return key


def pick() -> None:
    if MANIFEST.exists():
        sys.exit(f"{MANIFEST} already exists. Use 'download', or delete the file to pick again.")
    key = read_key()
    rows, seen = [], set()
    for search, wanted in SEARCHES.items():
        query = urllib.parse.urlencode({"query": search, "per_page": 40})
        reply = json.loads(fetch(f"https://api.pexels.com/v1/search?{query}", {"Authorization": key}))
        new = [photo for photo in reply["photos"] if photo["id"] not in seen][:wanted]
        for photo in new:
            seen.add(photo["id"])
            rows.append({
                "file": f"img_{len(rows) + 1:03}.jpg",  # neutral name, so nothing can match on it
                "search": search,
                "photographer": photo["photographer"],
                "page_url": photo["url"],
                "image_url": photo["src"]["large"],
            })
        print(f"{search}: {len(new)}")
    MANIFEST.parent.mkdir(exist_ok=True)
    with MANIFEST.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def download() -> None:
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        target = IMAGE_DIR / row["file"]
        if not target.exists():
            target.write_bytes(fetch(row["image_url"]))
    print(f"{len(rows)} images are in {IMAGE_DIR}")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    if command == "pick":
        pick()
        download()
    elif command == "download":
        download()
    else:
        sys.exit(__doc__)
