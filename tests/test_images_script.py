import csv
import importlib.util
import json
import urllib.error
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "scripts" / "images.py"


@pytest.fixture
def images(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("images_script", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "DATA", tmp_path)
    monkeypatch.setattr(module, "PAUSE_SECONDS", 0)
    monkeypatch.setattr(module, "SEARCHES", ["red fox", "gray wolf"])
    return module


def photo(photo_id):
    return {"id": photo_id, "title": None, "creator": "Zoë", "license": "cc0",
            "foreign_landing_url": f"https://p/{photo_id}", "thumbnail": f"https://i/{photo_id}"}


def fake_openverse(calls, broken=()):
    replies = {"red+fox": ["a", "b"], "gray+wolf": ["b", "c"]}

    def fetch(url):
        calls.append(url)
        if "api.openverse.org" in url:
            assert "license=cc0%2Cpdm" in url
            return json.dumps({"results": [photo(i) for q, ids in replies.items() if q in url for i in ids]}).encode()
        if url in broken:
            raise urllib.error.URLError("gone")
        return b"jpeg"

    return fetch


def test_repeats_are_skipped_and_a_dead_photo_does_not_stop_the_rest(images, monkeypatch, tmp_path):
    monkeypatch.setattr(images, "fetch", fake_openverse([], broken=["https://i/b"]))
    images.main()
    rows = list(csv.DictReader((tmp_path / "candidates.csv").open(encoding="utf-8")))
    assert [row["page_url"] for row in rows] == ["https://p/a", "https://p/b", "https://p/c"]
    assert sorted(p.name for p in (tmp_path / "candidates").iterdir()) == ["candidate_001.jpg", "candidate_003.jpg"]


def test_a_second_run_only_fetches_what_is_missing(images, monkeypatch, tmp_path):
    monkeypatch.setattr(images, "fetch", fake_openverse([]))
    images.main()
    (tmp_path / "candidates" / "candidate_002.jpg").unlink()
    calls = []
    monkeypatch.setattr(images, "fetch", fake_openverse(calls))
    images.main()
    assert calls == ["https://i/b"]


def test_throttling_stops_the_run_with_the_wait_time(images, monkeypatch):
    def throttled(*args, **kwargs):
        raise urllib.error.HTTPError("https://x", 429, "slow down", {"Retry-After": "60"}, None)

    monkeypatch.setattr(images.urllib.request, "urlopen", throttled)
    with pytest.raises(SystemExit, match="60 seconds"):
        images.main()
