# Outreach

Open-source, self-hostable **lead-discovery and personalized-outreach pipeline**.
You define a campaign (niche, region, offer, tone, criteria); Outreach discovers
public Instagram profiles from Google results, enriches and scores them, drafts a
short grounded message, queues it for **human review**, and sends approved
messages by email (or hands you a copy-ready DM).

> **No automated Instagram DMs — ever.** Instagram has no API for cold DMs and
> automating them violates Meta's terms. DMs are copy/paste; you mark them sent.
> See [docs/compliance.md](docs/compliance.md).

## Status

Phase 0 (foundation) is in place: typed settings, MySQL schema + migrations,
domain models, an adapter registry, a working LLM adapter family, a React shell,
and Docker/Make/CI tooling. The discovery → sending pipeline arrives in later
phases.

## Quickstart

```bash
cp .env.example .env            # then set OUTREACH_DB__PASSWORD, MYSQL_ROOT_PASSWORD, and your LLM key
make up                         # mysql + backend (runs migrations) + frontend
curl -s localhost:8000/health   # {"status":"ok","problems":[...]}
open http://localhost:5173      # the UI
```

Local development without Docker:

```bash
make setup                      # venv + backend deps + frontend deps
make dev-db                     # just MySQL
make migrate                    # alembic upgrade head
make api                        # backend on :8000
make web                        # frontend on :5173
```

## Checks

```bash
make lint          # ruff + eslint
make typecheck     # mypy --strict + tsc
make test          # backend + frontend unit tests
make test-integration   # backend tests that need MySQL
```

## Configuration

Everything is configured through environment variables prefixed `OUTREACH_`
(nested keys use `__`). See [docs/configuration.md](docs/configuration.md) and
`.env.example`. Secrets are read from the environment only and are never logged
or returned by the API.

## Adapters

Every external service (search, profile, LLM, email, tracing) sits behind an
adapter chosen by configuration. To add a provider, see
[docs/adapters.md](docs/adapters.md).

## Repository layout

```
backend/    FastAPI + SQLAlchemy + LangGraph (sync Python 3.12)
  src/outreach/{config,core,domain,db,adapters,services,graph,api,cli}
  migrations/   Alembic
  tests/        unit / integration / e2e
frontend/   React 18 + TypeScript + Vite + Tailwind
campaigns/  importable example campaign YAML
prompts/    editable Jinja2 prompt templates
docs/       architecture, configuration, adapters, compliance, decisions
```

## License & compliance

The custom Google scraper and any Instagram page fetching may violate those
sites' terms of service. Prefer the SERP API search adapter for a supported
path. Read [docs/compliance.md](docs/compliance.md) before running against real
targets.
