# AI Job Application Tracker

Paste a job posting, let an LLM extract the requirements as structured data, see how well they match your skills, and track every application in one dashboard.

> Status: Milestone 1 (backend skeleton) complete. Demo link coming with deployment.

## Tech stack

| Layer | Tools |
|---|---|
| Front-end | React, TypeScript (planned) |
| Back-end | FastAPI, Python 3.12 |
| Database | PostgreSQL 16, SQLAlchemy 2 |
| Auth | JWT (planned) |
| AI | LLM structured outputs validated with Pydantic (planned) |
| Quality | pytest, GitHub Actions (planned), Docker Compose |

## Run locally

**With Docker (easiest):**

```bash
docker compose up --build
```

Open http://localhost:8000/docs for the interactive API docs.

**Without Docker (for development):**

```bash
docker compose up -d db          # start only the database
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Run tests

Inside Docker (no local Python setup needed):

```bash
docker compose run --rm api pytest -v
```

Or locally, from the `backend/` folder with the virtual environment active: `pytest -v`

## Endpoints so far

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | App is running |
| GET | `/health/db` | App can reach PostgreSQL (503 if not) |

## Roadmap

- [x] Milestone 1: project structure, Docker Compose, health endpoints, tests
- [ ] Milestone 2: database models, migrations, user login with JWT
- [ ] Milestone 3: LLM requirement extraction and skill-gap analysis
- [ ] Milestone 4: evaluation set and accuracy metrics
- [ ] Milestone 5: React front-end and dashboard
- [ ] Milestone 6: CI with GitHub Actions and cloud deployment
