# Decisions

One line per resolved ambiguity. Newest last.

- Enum columns store the enum **value** (e.g. `discovered`), not the member name, via `values_callable` in `db.base.enum_column`.
- `(str, Enum)` and `StructuredResponse(BaseModel, Generic[T])` are kept verbatim per overview sections 8 and T0.5; the equivalent `StrEnum`/PEP-695 ruff suggestions (UP042/UP046) are ignored per-file.
- Comma-list settings (`SEARCH__PROVIDERS`, `CORS_ORIGINS`) use `Annotated[..., NoDecode]` so the before-validator splits the string instead of pydantic-settings JSON-decoding it.
- BIGINT-unsigned primary keys fall back to `INTEGER` on SQLite so autoincrement works in offline unit tests; MySQL keeps `BIGINT UNSIGNED`.
- Phase 0 ships only the `check` and `config` CLI commands; campaign import and pipeline commands arrive in later phases.
- Only `/health` is exposed by the API in Phase 0, matching the phase's "out of scope" list.

## Phase 1 (discovery)

- `SearchResult` gained `position` and `SearchPage` gained `has_more`; the Phase 0 models were extended (defaulted fields) rather than redefined, keeping existing tests green.
- SERP adapters map HTTP 429 **and** 5xx to `RateLimitedError` (transient, retried by `with_retries`); 401/403 and other 4xx map to `ProviderError` (permanent).
- `build_search` always wraps providers in a `FallbackSearchProvider` (even a single provider) so the per-run spend budget lives in one place; this deviates from the phase's "return the single provider directly".
- A `BudgetExceededError` on a paid provider falls through to the next (possibly free) provider; the chain only raises `BudgetExceededError` when budget was the sole blocker and nothing could serve.
- Do-not-contact handles are skipped (never inserted) and counted as `dnc`; no rejected lead row is created in Phase 1.
- Graph state carries `search_results` and `parsed_links` between nodes so resuming after a crash in `dedupe` does not re-run `search`.
- Phase 1 writes only `discovered` events (from the dedupe node); `generate_queries`/`search`/`parse` record stats only, since no `EventType` fits them.
- Checkpointer: `memory` and `sqlite` are verified offline. `mysql` uses the community `langgraph-checkpoint-mysql` package (lazy import, clear `ConfigError` if absent); it manages its own tables, so no `graph_checkpoints` migration was added.
- The sqlite checkpointer writes `graph_checkpoints.sqlite` in the working directory (no dedicated path setting exists) so `resume` can reach a prior `run`'s checkpoints.
- Parsing uses selectolax's `lexbor` backend; the `modest` backend is deprecated in selectolax 1.0.
- `custom_google` imports Playwright lazily inside the adapter so the module loads without a browser installed (mirrors the LLM adapters' lazy SDK imports).
- `outreach run --dry-run` executes the full graph but through a rollback-only DB session, so counts are produced without persisting leads.
