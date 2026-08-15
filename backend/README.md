# Medical Article Translation API

FastAPI backend for the English-to-Vietnamese medical article translation system.

## Local setup

Requirements: Python 3.12+ and PostgreSQL.

```bash
python -m venv .venv
.venv/Scripts/activate
python -m pip install -e ".[dev]"
copy .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Swagger UI is available at `http://localhost:8000/docs`. The initial endpoint is
`GET /api/v1/health`.

## Tests and lint

```bash
pytest
ruff check .
```

## Architecture

Each business domain lives under `app/modules/<domain>` and owns its API, service,
repository, schemas, models, and tests. Routes validate requests and call services;
services contain business logic; repositories are the only database-access layer.
Cross-module calls must target another module's service, never its repository.

