# AI Job Application Tracker

[![CI](https://github.com/GiftyAugustine/AI-JOB-APPLICATION-TRACKER/actions/workflows/ci.yml/badge.svg)](https://github.com/GiftyAugustine/AI-JOB-APPLICATION-TRACKER/actions/workflows/ci.yml)

Paste a job posting, let an LLM extract the requirements as structured data, see how well they match your skills, and track every application in one dashboard.

**Live demo:** _add your Render front-end URL here_ (free tier: the first request after 15 minutes of inactivity takes about a minute while the server wakes up)

## Architecture

```mermaid
flowchart LR
    U[Browser] --> F[React + TypeScript<br/>static site]
    F -- "REST + JWT" --> A[FastAPI<br/>Docker container]
    A -- SQLAlchemy --> D[(PostgreSQL)]
    A -- "strict JSON schema" --> L[LLM API<br/>Groq]
```

## Tech stack

| Layer | Tools |
|---|---|
| Front-end | React 19, TypeScript, Vite, React Router |
| Back-end | FastAPI, Python 3.12 |
| Database | PostgreSQL 16, SQLAlchemy 2, Alembic migrations |
| Auth | JWT bearer tokens, Argon2 password hashing |
| AI | LLM via OpenAI-compatible API (default: Groq), strict JSON-schema outputs, Pydantic validation with retry |
| Quality | pytest (87 tests), GitHub Actions CI, Docker Compose |
| Hosting | Render (API as Docker web service, front-end as static site), Neon (PostgreSQL) |

## Run locally

1. Copy `.env.example` to `backend/.env` and add your LLM API key (free at https://console.groq.com/keys).
   Without a key everything works except `/postings/analyze`, which answers 503.
2. Start:

```bash
docker compose up --build
```

On start-up the API container first applies database migrations (`alembic upgrade head`), then starts the server.
- App: http://localhost:5173
- API docs: http://localhost:8000/docs

The front-end's Vite dev server forwards `/api/*` requests to the backend, so the browser talks to a single origin (no CORS setup needed in development).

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
| POST | `/applications` | Bearer token | Add an application |
| GET | `/applications` | Bearer token | List your applications (optional `?status=interview`) |
| GET | `/applications/stats` | Bearer token | Counts per status, for the dashboard |
| GET | `/applications/{id}` | Bearer token | One application |
| PATCH | `/applications/{id}` | Bearer token | Update some fields, e.g. status |
| DELETE | `/applications/{id}` | Bearer token | Delete an application |

| GET | `/profile/skills` | Bearer token | Your skills |
| PUT | `/profile/skills` | Bearer token | Replace your skills list |
| POST | `/postings/analyze` | Bearer token | Paste a job posting → structured requirements + match score |

Every applications query is filtered by the logged-in user: you can never see or change another user's data (other users' items return 404).

## How the AI analysis works

1. The posting text is sent to the LLM with a system prompt and a **JSON schema generated from a Pydantic model** (`JobRequirements`), using the provider's strict structured-output mode.
2. The reply is **validated again with Pydantic**; an invalid reply is retried once, then the API answers 502.
3. Skills are **normalised** (`Postgres` → `postgresql`, `k8s` → `kubernetes`) and compared with your profile.
4. **Match score** = (2 × matched required + matched nice-to-have) / (2 × all required + all nice-to-have).

Tests use a fake LLM, so they run offline, for free, and in CI.

## Evaluation

The extraction is measured against a hand-labelled set of job postings (`backend/eval/`), with precision, recall and F1 per field:

```bash
docker compose run --rm api python -m eval.run_eval
```

| Field | Baseline F1 (prompt v1) | F1 (prompt v2) |
|---|---|---|
| required_skills | 0.88 | 0.98 |
| nice_to_have_skills | 0.95 | 0.97 |
| all_skills | 0.90 | 0.98 |
| languages | 0.93 | 1.00 |

10 synonym-heavy, partly German postings, model `openai/gpt-oss-20b` via Groq. Prompt v2 added rules for the three error patterns found in the baseline run (phrases instead of skill names, technologies outside the requirements section, optional languages). The prompt examples were deliberately not taken from the test set, to avoid data leakage. Run-to-run variation of the same prompt was about ±0.02 F1. Since the prompt was tuned on this same set, results on unseen postings may be lower.
Latest results: see [`backend/eval/results/latest.md`](backend/eval/results/latest.md). Labelling rules: [`backend/eval/README.md`](backend/eval/README.md).

## Deployment

| Part | Where | Notes |
|---|---|---|
| Database | Neon free plan | Connection string set as `DATABASE_URL`; migrations run on API start-up |
| API | Render free web service (Docker, root `backend/`) | Env vars: `DATABASE_URL`, `JWT_SECRET_KEY`, `LLM_API_KEY`, `CORS_ORIGINS`, `ENVIRONMENT=production` |
| Front-end | Render static site (root `frontend/`) | Build `npm ci && npm run build`, publish `dist`, env `VITE_API_URL`, rewrite `/*` → `/index.html` |

Production safeguards: the API refuses to start with the development JWT secret, CORS only allows the configured front-end origin, and AI analyses are rate-limited per user (`ANALYZE_LIMIT_PER_HOUR`, in-memory sliding window).

## Known limitations and next steps

- Rate limiting is in-memory (resets on restart, per instance); a multi-instance setup would use Redis.
- The JWT is stored in `localStorage`; an httpOnly cookie would protect it better against XSS.
- The evaluation set has 10 synthetic postings; adding real, unseen postings would make the scores more reliable.
- Free hosting sleeps after inactivity, so the first request can be slow.

## Project structure

```
frontend/
├── src/
│   ├── main.tsx         # entry point: router + auth provider
│   ├── App.tsx          # layout, navigation, routes, route guard
│   ├── api.ts           # all backend calls: token, JSON, errors
│   ├── auth.tsx         # login state (React Context)
│   ├── types.ts         # TypeScript types mirroring the API schemas
│   └── pages/           # Login, Dashboard, Analyze, Skills
└── vite.config.ts       # dev server + /api proxy
.github/workflows/ci.yml # tests + type check on every push
backend/
├── app/
│   ├── main.py          # FastAPI app, health endpoints, router setup
│   ├── config.py        # settings from environment variables
│   ├── db.py            # SQLAlchemy engine, session, get_db dependency
│   ├── models.py        # database tables
│   ├── schemas.py       # API input/output shapes (Pydantic)
│   ├── security.py      # password hashing, JWT create/verify
│   ├── deps.py          # get_current_user dependency
│   ├── skills.py        # skill normalisation + match score
│   ├── llm.py           # LLM client: structured output, validation, retry
│   ├── evaluation.py    # precision / recall / F1 metrics
│   ├── rate_limit.py    # per-user sliding-window rate limiter
│   └── routers/
│       ├── auth.py          # register, login, me
│       ├── applications.py  # CRUD + stats for applications
│       ├── profile.py       # your skills list
│       └── postings.py      # AI analysis endpoint
├── migrations/          # Alembic database migrations
├── eval/                # labelled postings + evaluation script
└── tests/
```

## Roadmap

- [x] Milestone 1: project structure, Docker Compose, health endpoints, tests
- [x] Milestone 2: users table, Alembic migrations, register/login with JWT
- [x] Milestone 3: applications table and CRUD endpoints (each user sees only their own)
- [x] Milestone 4: LLM requirement extraction and skill-gap analysis
- [x] Milestone 5: evaluation set and accuracy metrics
- [x] Milestone 6: React front-end and dashboard
- [x] Milestone 7: CI with GitHub Actions and cloud deployment
