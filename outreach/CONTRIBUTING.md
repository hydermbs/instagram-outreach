# Contributing

## Setup

```bash
make setup      # venv + backend deps + frontend deps
```

## Before you push

```bash
make lint && make typecheck && make test
```

Integration tests need MySQL:

```bash
make dev-db
make test-integration
```

## Conventions

- **Sync Python everywhere** in the backend pipeline (sync SQLAlchemy,
  `httpx.Client`, Playwright sync, sync LangGraph, plain `def` FastAPI endpoints).
  Do not introduce `async`.
- Full type hints; `mypy --strict` must stay clean on `src/`. `ruff` must stay
  clean (line length 100; rules `E,F,I,B,UP,SIM`).
- Keep files small and single-purpose; follow the folder layout in the project
  overview. New files go where the structure says they belong.
- **Everything configurable.** No hardcoded keys, hosts, model names, addresses,
  limits, or prompts. Add new settings to `config/settings.py`, `.env.example`,
  and `docs/configuration.md` together.
- Secrets are `SecretStr`, read from the environment only; never log or return a
  secret.
- Every external service goes behind an adapter with a `Fake*` and a factory;
  see `docs/adapters.md`.
- Migrations are reversible; every schema change is an Alembic migration.
- Record any ambiguity you resolved in `docs/decisions.md` (one line).
