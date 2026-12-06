"""
Entry point of the FastAPI app.

Run locally with:  uvicorn app.main:app --reload
("app.main" = file app/main.py, ":app" = the variable named app below)
"""
from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.routers import applications, auth, postings, profile

settings = get_settings()

# The FastAPI object. title/version appear on the auto-generated docs at /docs.
app = FastAPI(title=settings.app_name, version="0.4.0")

# Plug in the routers. Each one brings its own group of endpoints.
app.include_router(auth.router)
app.include_router(applications.router)
app.include_router(profile.router)
app.include_router(postings.router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    """Liveness check: answers if the web server is running.

    Cloud platforms and Docker call an endpoint like this to decide whether the
    app is up. It deliberately does not touch the database, so it stays fast.
    """
    return {"status": "ok", "environment": settings.environment}


@app.get(
    "/health/db",
    tags=["health"],
    # Document the 503 so it shows on /docs instead of "Undocumented".
    responses={503: {"description": "Database unreachable"}},
)
def health_db(db: Session = Depends(get_db)) -> dict[str, str]:
    """Readiness check: proves the app can actually reach PostgreSQL.

    Depends(get_db) = dependency injection: FastAPI calls get_db() for us and
    passes the session in. In tests we can swap get_db for a different one
    (see tests/test_health.py) without changing this code.
    """
    try:
        db.execute(text("SELECT 1"))  # cheapest possible query
    except SQLAlchemyError:
        # 503 = "Service Unavailable": server is up, but a dependency is not.
        raise HTTPException(status_code=503, detail="database unreachable")
    return {"status": "ok", "database": "reachable"}
