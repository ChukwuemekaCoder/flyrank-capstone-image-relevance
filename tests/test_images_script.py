import csv
import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "scripts" / "images.py"


@pytest.fixture
def images(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("images_script", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "MANIFEST", tmp_path / "data" / "images.csv")
    monkeypatch.setattr(module, "IMAGE_DIR", tmp_path / "data" / "images")
    monkeypatch.delenv("PEXELS_API_KEY", raising=False)
    return module


def photo(photo_id):
    return {"id": photo_id, "photographer": "Zoë", "url": f"https://p/{photo_id}", "src": {"large": f"https://i/{photo_id}"}}


def test_pick_skips_repeats_and_downloads(images, monkeypatch, tmp_path):
    (tmp_path / ".env").write_text('PEXELS_API_KEY="secret"\n')
    monkeypatch.setattr(images, "SEARCHES", {"red fox": 2, "gray wolf": 2})
    replies = {"red+fox": [1, 2, 3], "gray+wolf": [2, 4, 5]}

    def fake_fetch(url, headers=None):
        if "api.pexels.com" not in url:
            return b"jpeg"
        assert headers == {"Authorization": "secret"}
        ids = next(ids for query, ids in replies.items() if query in url)
        return json.dumps({"photos": [photo(i) for i in ids]}).encode()

    monkeypatch.setattr(images, "fetch", fake_fetch)
    images.pick()
    images.download()

    rows = list(csv.DictReader(images.MANIFEST.open(encoding="utf-8")))
    assert [row["page_url"] for row in rows] == ["https://p/1", "https://p/2", "https://p/4", "https://p/5"]
    assert len(list(images.IMAGE_DIR.iterdir())) == 4


def test_pick_without_a_key_explains_what_to_do(images):
    with pytest.raises(SystemExit, match="PEXELS_API_KEY"):
        images.pick()
