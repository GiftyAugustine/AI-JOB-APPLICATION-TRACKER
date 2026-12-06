"""
App settings, read from environment variables (or a .env file).

Why: secrets and environment-specific values (database password, JWT secret,
later the LLM API key) must never be hard-coded in the source. The same code
then runs on your laptop, in Docker and in the cloud, only the environment
variables change. This is the "config" rule of the 12-factor app.
"""
from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Each field is filled from the environment variable with the same name
    # (case-insensitive). Pydantic also checks the type: if a value is wrong,
    # the app fails at start-up with a clear error instead of failing later.
    app_name: str = "AI Job Application Tracker"
    environment: str = "development"

    # Default points at the Postgres container from docker-compose.yml.
    # "postgresql+psycopg" tells SQLAlchemy: database = PostgreSQL,
    # driver = psycopg (version 3).
    database_url: str = "postgresql+psycopg://tracker:tracker@localhost:5432/tracker"

    # --- Authentication (new in Milestone 2) ---
    # The secret used to SIGN login tokens. Anyone who knows it can create
    # valid tokens, so in the cloud we will set a long random value through an
    # environment variable. This default is only for local development.
    jwt_secret_key: str = "dev-only-secret-key-change-me-in-production-0123456789"
    # How long a login token stays valid. Short = safer if a token is stolen.
    access_token_expire_minutes: int = 60

    # --- LLM (new in Milestone 4) ---
    # Any provider with an OpenAI-compatible API works; only these 3 values change.
    # Default: Groq (free tier). The key comes from backend/.env, never from code.
    llm_api_key: str = ""  # empty = AI features switched off (endpoint answers 503)
    llm_base_url: str = "https://api.groq.com/openai/v1"
    # Model IDs change over time: copy the exact ID from the provider's console.
    llm_model: str = "openai/gpt-oss-120b"

    # --- Deployment (new in Milestone 7) ---
    # Which websites may call this API from a browser (comma-separated).
    # Locally the front-end uses Vite's proxy; in the cloud the front-end runs
    # on a different address, so the browser needs the API's permission (CORS).
    cors_origins: str = "http://localhost:5173"
    # Each analysis costs LLM quota. On a public URL anyone can register, so we
    # limit how many analyses one user can run per hour.
    analyze_limit_per_hour: int = 20

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, url: str) -> str:
        """Cloud providers (Neon, Render) give URLs like postgresql://... or
        postgres://... SQLAlchemy needs to be told which driver to use, so we
        rewrite them to postgresql+psycopg://... automatically."""
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url

    @model_validator(mode="after")
    def refuse_dev_secret_in_production(self) -> "Settings":
        """Fail fast: never run in production with the publicly known dev secret.
        Anyone who knows the secret could forge login tokens for any user."""
        if self.environment == "production" and self.jwt_secret_key.startswith("dev-only"):
            raise ValueError("Set a real JWT_SECRET_KEY when ENVIRONMENT=production")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        """'https://a.com, https://b.com' -> ['https://a.com', 'https://b.com']"""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    # Read a local .env file if one exists; ignore unknown variables.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    """Create the Settings object once and reuse it (lru_cache = simple cache)."""
    return Settings()
