import os

import psycopg
from fastapi import FastAPI, Response

app = FastAPI(title="Image matching engine")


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
