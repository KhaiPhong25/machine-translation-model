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

Swagger UI is available at `http://localhost:8000/docs`; the OpenAPI document is
available at `http://localhost:8000/openapi.json`, and ReDoc is at
`http://localhost:8000/redoc`. Swagger groups endpoints by domain and exposes the
`BearerAuth` JWT authorization input for saved-article actions. The initial endpoint
is `GET /api/v1/health`.

## Authentication API

- `POST /api/v1/auth/register` creates an account.
- `POST /api/v1/auth/login` returns an access/refresh JWT pair.
- `POST /api/v1/auth/refresh` rotates the single-use refresh token. Reusing an old
  token revokes the entire session family.
- `POST /api/v1/auth/logout` revokes the current session family.

Refresh-token identifiers are stored as SHA-256 hashes; passwords use Argon2id.

## Development seed data

After applying migrations, seed the two demo accounts:

```bash
alembic upgrade head
seed-auth-data
```

| Role | Email | Password |
|---|---|---|
| Admin | `admin@example.com` | `12345678` |
| User | `user@example.com` | `12345678` |

The command is idempotent and restores the configured names, roles, active status,
and demo password. These weak credentials are for local development/demo only.

## Article list API

`GET /api/v1/articles` returns published article cards. Supported query parameters:

- `q`: PostgreSQL English full-text search across title, abstract, and content; author
  names are also matched.
- `category`, `source`, `featured`, `published_from`, and `published_to`: filters.
- `sort`: `newest`, `oldest`, `title_asc`, `title_desc`, or `relevance`.
- `page` and `page_size`: one-based pagination; page size is limited to 100.

Example:

```text
GET /api/v1/articles?q=heart+disease&category=cardiology&sort=relevance&page=1&page_size=20
```

`GET /api/v1/articles/{article_id}` returns the complete content of one published
article. Authenticated users can save it with `POST /api/v1/articles/{article_id}/save`
and remove it with `DELETE /api/v1/articles/{article_id}/save`; both mutations are
idempotent and scoped to the bearer-token user.

`GET /api/v1/favorites` returns the authenticated user's saved article cards. It supports
one-based `page` and `page_size` parameters (maximum 100), and is scoped strictly to the
bearer-token user.

## Translation API

`POST /api/v1/articles/{article_id}/translate` translates the published English article into
Vietnamese for an authenticated user. It forwards each ordered source chunk to a remote Hugging
Face Inference Endpoint that hosts the
[`NguyenAn05/MedEV-MADLAD400-3B-LoRA`](https://huggingface.co/NguyenAn05/MedEV-MADLAD400-3B-LoRA)
LoRA adapter with its required `google/madlad400-3b-mt` base model. Long articles are split in
source order into chunks of at most `HTK_TRANSLATION_CHUNK_WORD_LIMIT` words.

Set `HTK_TRANSLATION_ENDPOINT_URL` and `HTK_TRANSLATION_ENDPOINT_TOKEN` in the backend runtime
environment. The token remains server-side and is never returned to the browser. The backend sends
`{"inputs": "English text", "parameters": {"target_language": "vi", "max_new_tokens": 200}}`
and accepts a custom-handler `translated_text_vi` response or standard Hugging Face translation
response fields. See `deployment/huggingface_endpoint/` for custom-handler files to upload to the
model repository before deploying a dedicated endpoint.

Each successful translation is saved as an immutable snapshot scoped to the authenticated user.
Retrieve the result with `GET /api/v1/translations/{translation_id}` and download its bilingual,
Vietnamese-font PDF using `GET /api/v1/translations/{translation_id}/export.pdf`. A translation
belonging to another user is returned as `404`, preventing disclosure of its content. After adding
the PDF dependency, rebuild the backend Docker image before deployment:

```bash
docker compose build api
docker compose up -d api
```

## Open Access article seed data

`seed-open-access-articles` queries the [Europe PMC REST API](https://europepmc.org/RestfulWebService),
then imports approximately 20 English Open Access articles with full-text XML. The seed
balances cardiovascular health, oncology, neurology, nutrition, and public-health topics.
Each record retains the Europe PMC URL, PMCID/PMID when available, source license, source
metadata, and a SHA-256 content hash.

```bash
alembic upgrade head
seed-open-access-articles
```

The operation is idempotent: a previously imported PMCID is skipped rather than duplicated.

## PDF export demo data

To test PDF export without waiting for the Hugging Face endpoint, run this after migrations:

```bash
seed-pdf-export-demo
```

It creates the published demo article **"I Am Handsome"** and an already translated Vietnamese
snapshot for `user@example.com` (password `12345678`). The command is idempotent and prints the
`translation_id`; log in as that user, then open:

```text
GET /api/v1/translations/{translation_id}/export.pdf
```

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
