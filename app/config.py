"""Settings, read from environment variables. See .env.example."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database_url: str
    gemini_api_key: str
    vision_model: str
    min_confidence: float
    daily_budget_usd: float
    seconds_between_calls: float
    image_dir: Path
    demo_api_key: str


def load_settings() -> Settings:
    env = os.environ
    return Settings(
        database_url=env["DATABASE_URL"],
        gemini_api_key=env.get("GEMINI_API_KEY", ""),
        vision_model=env.get("VISION_MODEL", "gemini-3.5-flash-lite"),
        min_confidence=float(env.get("MIN_CONFIDENCE", "0.70")),
        daily_budget_usd=float(env.get("DAILY_BUDGET_USD", "0.50")),
        seconds_between_calls=float(env.get("SECONDS_BETWEEN_CALLS", "5")),
        image_dir=Path(env.get("IMAGE_DIR", "data/images")),
        demo_api_key=env.get("DEMO_API_KEY", "demo-key"),
    )
