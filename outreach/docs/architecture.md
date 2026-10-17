# Architecture

Outreach is a sync Python backend (FastAPI + SQLAlchemy + LangGraph) with a
React frontend, backed by MySQL 8.

## The pipeline (in words)

1. **Queries** — expand campaign templates into Google queries.
2. **Search** — run queries through a search adapter (SERP API or a custom
   Google scraper, behind one interface).
3. **Links** — parse Instagram profile links out of results; validate and dedupe.
4. **Enrich** — fetch public profile data (bio, followers, link-in-bio) and
   crawl the linked website for services and a public email.
5. **Score** — an LLM scores fit against campaign criteria; a threshold gates.
6. **Draft** — an LLM writes a short message grounded in stored source facts.
7. **Review** — a human approves, edits, or rejects each draft.
8. **Send** — approved email goes out via SMTP/Resend within caps and windows;
   DMs are copy-ready for the user to send by hand.

Every lead carries a `status` and an append-only `events` trail.

## Layering

```
domain   → pydantic models, no IO, imports nothing from the project
core     → errors, enums, registry, retry, clock
db       → SQLAlchemy models, session, repositories
adapters → external services behind abstract interfaces + fakes
services → business logic (no FastAPI, no LangGraph imports)
graph    → LangGraph nodes and wiring
api/cli  → entry points
```

Dependencies only ever point downward. `services` may use `domain`, `db`,
`adapters`, and `core`; `graph`, `api`, and `cli` use `services`.

## Adapters

Each adapter family (`llm`, `search`, `profile`, `email`, `tracing`) has a base
interface, one or more real implementations registered by name, a `Fake*` for
tests, and a factory that builds the configured implementation. Core code
depends only on the base interface. See [adapters.md](adapters.md).

## Configuration & secrets

All configuration is environment-driven (`OUTREACH_*`). Secrets are
`SecretStr`, never logged or returned; the API and CLI only emit the redacted
form. See [configuration.md](configuration.md).

## Idempotency

Re-running anything is safe: leads are unique by normalized handle, messages
carry an `idempotency_key`, and the send queue is keyed per message.
