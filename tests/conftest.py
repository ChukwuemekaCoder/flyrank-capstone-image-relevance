import json
import os

import psycopg
import pytest

from app.config import Settings
from app.data import db, tenants
from app.services.ai import AIReply

SERVER = os.environ.get("TEST_DATABASE_SERVER", "postgresql://capstone:capstone@localhost:5433")
GOOD_TAGS = {
    "subject": "red fox",
    "category": "animal",
    "attributes": ["orange fur", "snow"],
    "caption": "A red fox standing in snow.",
    "confidence": 0.94,
}


@pytest.fixture(scope="session")
def test_database():
    """A separate database, rebuilt for each test run, so tests never touch real results."""
    try:
        with psycopg.connect(f"{SERVER}/postgres", autocommit=True, connect_timeout=3) as conn:
            conn.execute("DROP DATABASE IF EXISTS capstone_test")
            conn.execute("CREATE DATABASE capstone_test")
    except psycopg.OperationalError as error:
        pytest.fail(f"These tests need Postgres. Run `docker compose up -d db` first. ({error})")
    url = f"{SERVER}/capstone_test"
    with db.connect(url) as conn:
        db.migrate(conn)
    return url


@pytest.fixture
def settings(test_database, tmp_path):
    for name in ("one.jpg", "two.jpg"):
        (tmp_path / name).write_bytes(f"bytes of {name}".encode())
    return Settings(
        database_url=test_database,
        gemini_api_key="",
        vision_model="gemini-3.5-flash-lite",
        min_confidence=0.7,
        daily_budget_usd=0.5,
        seconds_between_calls=0,
        image_dir=tmp_path,
        demo_api_key="demo-key",
    )


@pytest.fixture
def conn(settings):
    with db.connect(settings.database_url) as connection:
        connection.execute("TRUNCATE tenants, images, image_tags, jobs, ai_calls RESTART IDENTITY")
        yield connection


@pytest.fixture
def tenant(conn):
    return tenants.create_tenant(conn, "Test", "test-key")


class FakeVision:
    """Gives prepared answers in order: a dict or string is a reply, an exception is raised."""

    def __init__(self, *answers):
        self.answers = list(answers)

    def describe(self, image, prompt, schema):
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        text = answer if isinstance(answer, str) else json.dumps(answer)
        return AIReply(text=text, input_tokens=1000, output_tokens=100)
