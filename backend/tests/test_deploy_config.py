"""Tests for deployment-related settings: database URL rewriting and CORS."""
import pytest
from pydantic import ValidationError

from app.config import Settings


def test_plain_postgresql_url_gets_psycopg_driver():
    url = Settings(database_url="postgresql://u:p@host/db?sslmode=require").database_url
    assert url == "postgresql+psycopg://u:p@host/db?sslmode=require"


def test_short_postgres_scheme_is_rewritten_too():
    assert Settings(database_url="postgres://u:p@host/db").database_url.startswith(
        "postgresql+psycopg://"
    )


def test_url_with_driver_is_unchanged():
    url = "postgresql+psycopg://u:p@host/db"
    assert Settings(database_url=url).database_url == url


def test_cors_origin_list_splits_and_strips():
    settings = Settings(cors_origins="https://a.example, https://b.example ,")
    assert settings.cors_origin_list == ["https://a.example", "https://b.example"]


def test_cors_allows_configured_origin_only(client):
    # A browser sends this "preflight" OPTIONS request before a cross-origin call
    preflight = {"Access-Control-Request-Method": "GET"}
    allowed = client.options("/health", headers={"Origin": "http://localhost:5173", **preflight})
    blocked = client.options("/health", headers={"Origin": "https://evil.example", **preflight})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "access-control-allow-origin" not in blocked.headers


def test_production_refuses_dev_jwt_secret():
    with pytest.raises(ValidationError):
        Settings(environment="production")  # default secret starts with "dev-only"


def test_production_accepts_real_secret():
    settings = Settings(environment="production", jwt_secret_key="a-long-random-value-from-openssl")
    assert settings.environment == "production"
