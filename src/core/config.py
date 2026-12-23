import os

from sqlalchemy import URL


def require(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise SystemExit(f"Missing setting {name}: fill it in .env")
    return value


def database_url() -> str | URL:
    if url := os.getenv("DATABASE_URL"):
        return url
    return URL.create("postgresql+psycopg", username="social", password=require("POSTGRES_PASSWORD"),
                      host="db", port=5432, database="social")
