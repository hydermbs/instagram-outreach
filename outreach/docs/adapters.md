# Adapters

Every external service sits behind an adapter family in
`backend/src/outreach/adapters/<family>/`:

```
base.py      abstract interface (ABC) + typed request/response models
<impl>.py    a real implementation, decorated @register("<family>", "<name>")
fake.py      a deterministic in-memory fake for tests
factory.py   build_<family>(settings) -> instance chosen by settings
```

Core code imports only `base.py`. The factory imports the implementation
modules so their `@register` decorators run, then resolves the class by the name
in settings via `core.registry.get`.

## Add a provider in under 10 lines of steps

1. Create `adapters/<family>/<name>.py`.
2. Subclass the family's base class.
3. Decorate it: `@register("<family>", "<name>")`.
4. Set `name: ClassVar[str] = "<name>"`.
5. In `__init__`, read config off the relevant settings group; raise
   `ConfigError` if a required key is missing.
6. Raise only typed errors from `core.errors` (`ProviderError`,
   `RateLimitedError`, `BlockedError`, `ConfigError`, `NotFoundError`).
7. Import the module in the family's `factory.py` so the decorator runs.
8. Add any new settings keys to `config/settings.py`, `.env.example`, and
   `docs/configuration.md` together.
9. Add a factory test asserting the right class is built for the new name.

## Example (LLM family)

```python
from typing import ClassVar
from outreach.adapters.llm.base import LLMClient, LLMResponse
from outreach.core.registry import register

@register("llm", "myprovider")
class MyProviderLLM(LLMClient):
    name: ClassVar[str] = "myprovider"
    def __init__(self, settings): ...
    def complete(self, system, user, *, temperature=None, max_tokens=None) -> LLMResponse: ...
```

`complete_structured` is provided by the base class: it asks for JSON matching a
pydantic schema, validates it, retries once with the error appended, then raises
`ProviderError`.

## Search family

`adapters/search/` implements `SearchProvider` (`base.py`): `search(query, *, page,
num, country, language) -> SearchPage`, a `cost_per_call_usd`, and `close()`.
`SearchResult`/`SearchPage` live in `domain/search.py`.

| Provider | Name | Notes |
| --- | --- | --- |
| Serper.dev | `serper` | POST JSON API; key `SEARCH__SERPER_API_KEY`. |
| SerpAPI | `serpapi` | GET JSON API; key `SEARCH__SERPAPI_API_KEY`. |
| Custom Google | `custom_google` | Playwright scraper; free; **see compliance**. |
| Fake | (tests) | `FakeSearchProvider`, canned pages + error-on-call-N. |

- Keys are validated at build time: a missing key raises `ConfigError` before the
  first call, never mid-run.
- Error mapping is uniform: 429/5xx -> `RateLimitedError` (retried via
  `with_retries`), 401/403 -> `ProviderError`, bot walls -> `BlockedError`.
- `SEARCH__PROVIDERS` is an ordered comma list. `build_search(settings)` returns a
  `FallbackSearchProvider` that tries each provider in order, falling through on
  `RateLimitedError`/`BlockedError`/`ProviderError` and recording the serving
  provider in `SearchPage.provider`.
- A `SearchBudget` (from `SEARCH__MAX_SPEND_USD_PER_RUN`) stops paid calls before
  they exceed the cap; free providers (cost 0) never trip it.

### Custom Google scraper

All CSS selectors and parsing live in `google_selectors.py` behind the pure
`parse_results_html(html)` so parsing is testable without a browser. On a block
(`/sorry/`, "unusual traffic", CAPTCHA) the adapter raises `BlockedError`, records
a cooldown, and refuses further calls until `SEARCH__CUSTOM_GOOGLE__COOLDOWN_MINUTES`
elapses. It never solves CAPTCHAs, uses stealth plugins, or rotates identities.
