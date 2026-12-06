# AI Job Application Tracker

[![CI](https://github.com/GiftyAugustine/AI-JOB-APPLICATION-TRACKER/actions/workflows/ci.yml/badge.svg)](https://github.com/GiftyAugustine/AI-JOB-APPLICATION-TRACKER/actions/workflows/ci.yml)

A full-stack web app that turns a pasted job posting into structured requirements with an LLM, compares them with your skills profile, and tracks every application in one dashboard.

**React + TypeScript · FastAPI · PostgreSQL · JWT · LLM structured outputs · Docker · GitHub Actions**

<!--
Screenshots: run the app locally, take screenshots (Cmd + Shift + 4 on macOS),
save them as docs/screenshots/analyze.png and docs/screenshots/dashboard.png,
then remove this comment block and the comment markers around the images below.

![Analyze a job posting](docs/screenshots/analyze.png)
![Application dashboard](docs/screenshots/dashboard.png)
-->

---

## Contents

- [Features](#features)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [How the AI analysis works](#how-the-ai-analysis-works)
- [Evaluation](#evaluation)
- [Getting started](#getting-started)
- [Configuration](#configuration)
- [Running tests and the evaluation](#running-tests-and-the-evaluation)
- [API reference](#api-reference)
- [Project structure](#project-structure)
- [Security and design decisions](#security-and-design-decisions)
- [Deployment guide](#deployment-guide)
- [Known limitations and next steps](#known-limitations-and-next-steps)

---

## Features

- **Paste a job posting, get structured requirements.** The LLM extracts the job title, company, location, working hours, languages, required skills and nice-to-have skills as validated JSON. English and German postings are supported.
- **Skill match score and gap analysis.** Requirements are compared with your skills profile. Spelling variants are matched (`Postgres` = `PostgreSQL`, `k8s` = `Kubernetes`), and you see which required and nice-to-have skills you have and which are missing.
- **Application tracking.** Save an analysed posting as an application with one click, or add one by hand. Track the status (saved → applied → interview → offer / rejected), with counts per status on the dashboard.
- **User accounts.** Registration and login with JWT; every user sees only their own data.
- **Measured AI quality.** A hand-labelled evaluation set and script report precision, recall and F1 for every extracted field.

## Architecture

```mermaid
flowchart LR
    U[Browser] --> F[React + TypeScript<br/>Vite]
    F -- "REST + JWT" --> A[FastAPI]
    A -- "SQLAlchemy" --> D[(PostgreSQL)]
    A -- "strict JSON schema" --> L[LLM API<br/>Groq, OpenAI-compatible]
```

In development, the Vite dev server forwards `/api/*` to FastAPI, so the browser talks to a single origin and no CORS setup is needed. In production, the front-end calls the API's public URL and the API allows that origin through CORS.

## Tech stack

| Layer | Tools |
|---|---|
| Front-end | React 19, TypeScript, Vite, React Router, plain CSS |
| Back-end | FastAPI, Python 3.12, Pydantic v2 |
| Database | PostgreSQL 16, SQLAlchemy 2, Alembic migrations |
| Auth | JWT bearer tokens (PyJWT), Argon2 password hashing (pwdlib) |
| AI | `openai/gpt-oss-120b` via Groq's OpenAI-compatible API, strict JSON-schema structured outputs with two fallback strategies, Pydantic validation |
| Quality | pytest (91 tests), GitHub Actions CI, labelled evaluation set |
| Infrastructure | Docker, Docker Compose |

## How the AI analysis works

1. **Prompt + schema.** The posting is sent to the LLM with a system prompt (extraction rules) and a JSON schema generated directly from the Pydantic model `JobRequirements`. The same class is used to validate the reply, so the schema and the validation can never drift apart.
2. **Three strategies, each looser for the model, never looser for our checks:**
   1. *Strict structured output:* the provider constrains the model to the schema (every field required, no extra fields).
   2. *JSON mode:* used if the provider rejects the generated JSON or the reply is invalid; valid JSON is guaranteed and the schema is described in the prompt.
   3. *Plain text:* no format constraint; the JSON is extracted from the reply (e.g. from a Markdown code block).
3. **Validation.** Every reply is validated with Pydantic. Errors that a retry can't fix (invalid key, rate limit) fail immediately. If all strategies fail, the API answers `502 Bad Gateway` with a friendly message and logs the real reason for the developer.
4. **Skill normalisation.** Names are lower-cased, whitespace is collapsed, and synonyms are mapped to one canonical form before comparing.
5. **Match score.** Required skills count double:

   ```
   score = (2 × matched required + matched nice-to-have) / (2 × all required + all nice-to-have)
   ```

   Example: 3 of 4 required and 1 of 2 nice-to-have → (6 + 1) / (8 + 2) = **70 %**. If a posting lists no skills, no score is shown.

The LLM client uses the official `openai` Python library with a configurable `base_url`, so switching to another OpenAI-compatible provider only means changing three environment variables.

## Evaluation

The extraction is measured against a hand-labelled set of job postings in [`backend/eval/`](backend/eval/), using **precision** (of what the model listed, how much was correct), **recall** (of what the posting contained, how much the model found) and **F1**, micro-averaged over all postings.

| Field | 20b, prompt v1 | 20b, prompt v2 | **120b, prompt v2 (current)** |
|---|---|---|---|
| required_skills | 0.88 | 0.98 | **0.96** |
| nice_to_have_skills | 0.95 | 0.97 | **0.90** |
| all_skills | 0.90 | 0.98 | **0.94** |
| languages | 0.93 | 1.00 | **1.00** |
| company / job title | 10/10 | 10/10 | **10/10** |

**Set-up:** 10 synonym-heavy, partly German postings; models `openai/gpt-oss-20b` and `openai/gpt-oss-120b` via Groq.

**Prompt v1 → v2:** the baseline run showed three error patterns: phrases returned instead of skill names, technologies missed outside the requirements section, and optional languages skipped. Prompt v2 added one rule for each. The examples in the prompt were deliberately **not** taken from the test set, to avoid data leakage.

**Why the current model is 120b despite a lower score on this set:** the 20b model failed completely on a real 3,050-character posting (the provider rejected its generated JSON in both strict and JSON mode), while 120b handled it. Most of 120b's remaining differences are naming rather than missed skills: `Retrieval-Augmented Generation` instead of the label `RAG` (not yet in the synonym list), and `Hugging Face` + `Transformers` instead of `Hugging Face Transformers`. Genuine misses were LangChain and Google Cloud (written as "GCP"). Reliability on real postings was judged more important than a few points on a small synthetic set.

**Caveats:** two runs of the same set-up varied by about ±0.02 F1, so smaller differences are noise. The prompt was tuned on this same set, so results on unseen postings may differ; adding real postings is the next step (see the [labelling guidelines](backend/eval/README.md)).

Full reports: [`backend/eval/results/`](backend/eval/results/).

## Getting started

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- A free LLM API key from [Groq](https://console.groq.com/keys) (only needed for the AI analysis; everything else works without it)

No local Python or Node.js installation is needed: everything runs in containers.

### Run it

```bash
git clone https://github.com/GiftyAugustine/AI-JOB-APPLICATION-TRACKER.git
cd AI-JOB-APPLICATION-TRACKER

cp .env.example backend/.env      # then open backend/.env and set LLM_API_KEY
docker compose up --build
```

| Service | URL |
|---|---|
| App (front-end) | http://localhost:5173 |
| Interactive API docs | http://localhost:8000/docs |

On start-up, the API container applies all database migrations (`alembic upgrade head`) before starting the server. The first start takes a few minutes while images and packages download.

### Stop and clean up

```bash
docker compose down        # stop, keep data
docker compose down -v     # stop and delete the database and node_modules volumes
```

## Configuration

All settings are environment variables, read by Pydantic Settings (`backend/app/config.py`). Secrets go in `backend/.env`, which is git-ignored. `.env.example` is the template.

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | local Docker Postgres | Connection string; `postgresql://` URLs from cloud providers are rewritten to use the psycopg driver automatically |
| `JWT_SECRET_KEY` | development value | Signs login tokens. **Must** be a long random value in production (`openssl rand -base64 48`); the API refuses to start in production with the default |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime |
| `LLM_API_KEY` | empty | LLM provider key; empty = AI analysis switched off (`503`) |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` | Any OpenAI-compatible endpoint |
| `LLM_MODEL` | `openai/gpt-oss-120b` | Model ID, copied from the provider's console |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated front-end origins allowed to call the API |
| `ANALYZE_LIMIT_PER_HOUR` | `20` | Max AI analyses per user per hour |
| `ENVIRONMENT` | `development` | Set to `production` to enable production checks |

The front-end reads one variable at **build time**: `VITE_API_URL` (the API's public URL). It isn't needed locally, where `/api` is proxied.

## Running tests and the evaluation

```bash
# Backend: 91 tests (in-memory SQLite and a fake LLM, so no database or API key needed)
docker compose run --rm api pytest -v

# Front-end: TypeScript type check + production build
docker compose exec frontend npm run build

# Evaluation against the real LLM (needs LLM_API_KEY)
docker compose run --rm api python -m eval.run_eval            # all cases
docker compose run --rm api python -m eval.run_eval --limit 2  # quick check
```

After changing backend code, rebuild the image first (`docker compose build api`); the code is copied into the image at build time.

**Continuous integration:** [GitHub Actions](.github/workflows/ci.yml) runs the backend tests and the front-end type check and build on every push and pull request.

## API reference

Interactive documentation with request and response schemas is generated by FastAPI at `/docs`.

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | – | Liveness: the server is running |
| GET | `/health/db` | – | Readiness: the database is reachable (`503` if not) |
| POST | `/auth/register` | – | Create an account (JSON: `email`, `password` ≥ 8 characters) |
| POST | `/auth/login` | – | Get a JWT (form fields: `username` = email, `password`) |
| GET | `/auth/me` | Bearer | Current user |
| POST | `/applications` | Bearer | Add an application |
| GET | `/applications` | Bearer | List your applications, newest first (optional `?status=interview`) |
| GET | `/applications/stats` | Bearer | Counts per status |
| GET | `/applications/{id}` | Bearer | One application |
| PATCH | `/applications/{id}` | Bearer | Update some fields, e.g. `{"status": "interview"}` |
| DELETE | `/applications/{id}` | Bearer | Delete an application (`204`) |
| GET | `/profile/skills` | Bearer | Your skills |
| PUT | `/profile/skills` | Bearer | Replace your skills list |
| POST | `/postings/analyze` | Bearer | Posting text → structured requirements + match (`429` over the hourly limit, `502` LLM failure, `503` not configured) |

## Project structure

```
.
├── .github/workflows/ci.yml       # tests + type check on every push
├── docker-compose.yml             # db, api, frontend
├── .env.example                   # configuration template (no secrets)
├── backend/
│   ├── Dockerfile
│   ├── alembic.ini
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                # FastAPI app, CORS, health endpoints, routers
│   │   ├── config.py              # settings from environment variables + production checks
│   │   ├── db.py                  # SQLAlchemy engine, session, get_db dependency
│   │   ├── models.py              # tables: users, applications, user_skills
│   │   ├── schemas.py             # API input/output shapes (Pydantic)
│   │   ├── security.py            # Argon2 hashing, JWT create/verify
│   │   ├── deps.py                # get_current_user dependency
│   │   ├── llm.py                 # LLM client: strict structured output, validation, retry
│   │   ├── skills.py              # skill normalisation + match score
│   │   ├── evaluation.py          # precision / recall / F1
│   │   ├── rate_limit.py          # per-user sliding-window rate limiter
│   │   └── routers/
│   │       ├── auth.py            # register, login, me
│   │       ├── applications.py    # CRUD + stats
│   │       ├── profile.py         # skills profile
│   │       └── postings.py        # AI analysis
│   ├── migrations/                # Alembic migrations (0001 users, 0002 applications, 0003 skills)
│   ├── eval/
│   │   ├── cases/                 # hand-labelled postings (one JSON file each)
│   │   ├── results/               # evaluation reports
│   │   ├── run_eval.py            # evaluation script
│   │   └── README.md              # metrics + labelling guidelines
│   └── tests/                     # 91 pytest tests
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.ts             # dev server + /api proxy
    └── src/
        ├── main.tsx               # entry point: router + auth provider
        ├── App.tsx                # layout, navigation, routes, route guard
        ├── api.ts                 # all backend calls: token, JSON, errors
        ├── auth.tsx               # login state (React Context)
        ├── types.ts               # TypeScript types mirroring the API schemas
        ├── index.css
        └── pages/                 # Login, Dashboard, Analyze, Skills
```

## Security and design decisions

| Decision | Why |
|---|---|
| Argon2 password hashing with a per-password salt | A database leak exposes only slow-to-crack hashes, never passwords |
| Same error for "unknown email" and "wrong password" | Prevents finding out which emails have accounts |
| Every query filtered by the logged-in user; other users' items return `404`, not `403` | Users can't read or change each other's data, and `404` doesn't reveal that an item exists |
| `user_id` taken from the token, never from the request body | Nobody can create data in another user's account |
| Separate SQLAlchemy models and Pydantic schemas | Fields like `hashed_password` can never be returned by the API |
| API refuses to start in production with the development JWT secret | Fail fast: a known secret would allow forged tokens |
| CORS allows only the configured front-end origins | Other websites can't call the API from a user's browser |
| Per-user rate limit on AI analyses | Protects the LLM quota on a public URL |
| LLM output validated with Pydantic even in strict mode | External output is never trusted blindly |
| Fallback strategies only for generation failures; friendly error for users, real reason in the logs | Retries happen only where they can help, and failures are debuggable |
| Tests use SQLite and a fake LLM via FastAPI dependency overrides | Fast, free, offline and repeatable, so they can run in CI |
| Alembic migrations run on container start | A fresh database always gets the correct schema, locally and in the cloud |
| `PATCH` with `exclude_unset`; required fields can't be set to `null` | Partial updates never overwrite unsent fields or crash on `NOT NULL` columns |
| Secrets only in git-ignored `.env`; GitHub push protection enabled | API keys never reach the repository |

## Deployment guide

The project is deployment-ready but not currently hosted. A free set-up that fits it:

| Part | Service | Settings |
|---|---|---|
| Database | Neon free plan (Postgres, no expiry) | Copy the connection string into `DATABASE_URL` |
| API | Render free web service | Runtime Docker, root directory `backend`, health check `/health`; env vars `DATABASE_URL`, `JWT_SECRET_KEY`, `LLM_API_KEY`, `ENVIRONMENT=production`, `CORS_ORIGINS=<front-end URL>` |
| Front-end | Render static site | Root directory `frontend`, build `npm ci && npm run build`, publish `dist`, env `VITE_API_URL=<API URL>`, rewrite `/*` → `/index.html` |

The API reads the port from `$PORT` and runs migrations on start-up. The rewrite rule is needed because React Router handles paths like `/skills` in the browser. Free web services sleep after a period of inactivity, so the first request afterwards is slow.

## Known limitations and next steps

- **Evaluation set:** 10 synthetic, fairly short postings, and the prompt was tuned on them. They didn't reveal the failure of the smaller model on a long real posting. Next: add real, unseen postings and report results on those separately.
- **Generic requirements:** a posting asking for "Databases" or "APIs" isn't matched by specific skills like PostgreSQL or REST APIs, and lists of examples ("tools such as X, Y or Z") count as separate requirements, which makes the score too strict for some postings. Next: a small skill taxonomy and an "any of these" rule.
- **Synonyms:** the list is hand-written and incomplete (e.g. `Retrieval-Augmented Generation` → `RAG` is missing).
- **Rate limiting** is in memory: it resets on restart and counts per instance. A multi-instance set-up would store counts in Redis.
- **Token storage:** the JWT is kept in `localStorage`; an httpOnly cookie would protect it better against XSS.
- **Front-end tests:** the front-end is type-checked in CI but has no component tests yet (e.g. Vitest + React Testing Library).
- **Ideas:** save the extracted requirements and match score with each application, show trends on the dashboard, suggest learning resources for frequently missing skills.

---

**Author:** Gifty Augustine · M.Sc. Computer Science, University of Passau · [GitHub](https://github.com/GiftyAugustine)
