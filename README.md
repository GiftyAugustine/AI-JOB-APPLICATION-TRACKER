# AI Job Application Tracker

Paste a job posting, let an LLM extract the requirements as structured data, see how well they match your skills, and track every application in one dashboard.

> Status: Milestone 2 (user accounts with JWT login) complete. Demo link coming with deployment.

## Tech stack

| Layer | Tools |
|---|---|
| Front-end | React, TypeScript (planned) |
| Back-end | FastAPI, Python 3.12 |
| Database | PostgreSQL 16, SQLAlchemy 2, Alembic migrations |
| Auth | JWT bearer tokens, Argon2 password hashing |
| AI | LLM structured outputs validated with Pydantic (planned) |
| Quality | pytest, GitHub Actions (planned), Docker Compose |

## Run locally

```bash
docker compose up --build
```

On start-up the API container first applies database migrations (`alembic upgrade head`), then starts the server.
Open http://localhost:8000/docs for the interactive API docs.

## Run tests

```bash
docker compose run --rm api pytest -v
```

Tests use an in-memory SQLite database, so they don't touch your real data.

## Endpoints

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | – | App is running |
| GET | `/health/db` | – | App can reach PostgreSQL (503 if not) |
| POST | `/auth/register` | – | Create an account (JSON: email, password) |
| POST | `/auth/login` | – | Get a JWT (form fields: username = email, password) |
| GET | `/auth/me` | Bearer token | Current user |

## Project structure

```
backend/
├── app/
│   ├── main.py          # FastAPI app, health endpoints, router setup
│   ├── config.py        # settings from environment variables
│   ├── db.py            # SQLAlchemy engine, session, get_db dependency
│   ├── models.py        # database tables
│   ├── schemas.py       # API input/output shapes (Pydantic)
│   ├── security.py      # password hashing, JWT create/verify
│   ├── deps.py          # get_current_user dependency
│   └── routers/auth.py  # register, login, me
├── migrations/          # Alembic database migrations
└── tests/
```

## Roadmap

- [x] Milestone 1: project structure, Docker Compose, health endpoints, tests
- [x] Milestone 2: users table, Alembic migrations, register/login with JWT
- [ ] Milestone 3: applications table and CRUD endpoints (each user sees only their own)
- [ ] Milestone 4: LLM requirement extraction and skill-gap analysis
- [ ] Milestone 5: evaluation set and accuracy metrics
- [ ] Milestone 6: React front-end and dashboard
- [ ] Milestone 7: CI with GitHub Actions and cloud deployment
