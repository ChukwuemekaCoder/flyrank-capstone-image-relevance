import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, Response

from app.config import load_settings
from app.data import db
from app.http.routes import router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    with db.connect(load_settings().database_url) as conn:
        db.migrate(conn)
    yield


app = FastAPI(title="Image matching engine", lifespan=lifespan)
app.include_router(router)


def database_is_up() -> bool:
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=2) as connection:
            connection.execute("SELECT 1")
        return True
    except (KeyError, psycopg.Error):
        return False


@app.get("/health")
def health(response: Response) -> dict[str, str]:
    if database_is_up():
        return {"status": "ok", "database": "up"}
    response.status_code = 503
    return {"status": "unavailable", "database": "down"}
