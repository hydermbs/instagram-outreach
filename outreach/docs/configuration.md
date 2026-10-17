# Configuration

Every configurable value is an environment variable with the prefix `OUTREACH_`.
Nested settings use `__` (double underscore) as the delimiter, e.g.
`OUTREACH_LLM__API_KEY` populates `Settings.llm.api_key`.

Load order: process environment, then `.env`. Secrets are never logged or
returned by the API — the `/health` endpoint and `outreach config` only ever
emit the redacted form (`***` for a set secret, `null` for an unset one).

Copy `.env.example` to `.env` and fill in your own values.

## App

| Key | Meaning | Default |
| --- | --- | --- |
| `ENV` | `dev` / `test` / `prod` / `demo` | `dev` |
| `LOG_LEVEL` | Python log level | `INFO` |
| `SECRET_KEY` | Signs unsubscribe tokens; set a long random value | `changeme` |
| `CORS_ORIGINS` | Comma-separated allowed origins | `http://localhost:5173` |
| `TIMEZONE` | IANA timezone for send windows | `UTC` |
| `PROMPTS_DIR` | Directory of Jinja2 prompt templates | `prompts` |

## Database (`DB__`)

| Key | Meaning | Default |
| --- | --- | --- |
| `DB__URL` | Full SQLAlchemy URL; wins over the parts below | _(unset)_ |
| `DB__HOST` / `DB__PORT` | MySQL host / port | `localhost` / `3306` |
| `DB__USER` / `DB__PASSWORD` | Credentials (URL-encoded when the URL is built) | `outreach` / _(empty)_ |
| `DB__NAME` | Database name | `outreach` |
| `DB__POOL_SIZE` | Connection pool size | `5` |
| `DB__ECHO` | Echo SQL to logs | `false` |

## LLM (`LLM__`)

| Key | Meaning | Default |
| --- | --- | --- |
| `LLM__PROVIDER` | `anthropic` / `openai` / `openai_compatible` | `anthropic` |
| `LLM__API_KEY` | Provider API key (required for anthropic/openai) | _(unset)_ |
| `LLM__MODEL` | Model id | _(empty)_ |
| `LLM__BASE_URL` | Base URL (required for `openai_compatible`) | _(unset)_ |
| `LLM__TEMPERATURE` | Sampling temperature | `0.7` |
| `LLM__TIMEOUT_S` | Per-request timeout | `30` |
| `LLM__MAX_RETRIES` | Transient-error retries | `3` |
| `LLM__MAX_OUTPUT_TOKENS` | Max output tokens | `1024` |
| `LLM__COST_PER_MTOK_IN` / `_OUT` | $ per million tokens (for cost tracking) | `0.0` |

## Search (`SEARCH__`)

| Key | Meaning | Default |
| --- | --- | --- |
| `SEARCH__PROVIDERS` | Ordered comma list, e.g. `serper,custom_google` | `serper` |
| `SEARCH__SERPER_API_KEY` / `SEARCH__SERPAPI_API_KEY` | Provider keys | _(unset)_ |
| `SEARCH__COUNTRY` / `SEARCH__LANGUAGE` | Locale for queries | `us` / `en` |
| `SEARCH__RESULTS_PER_PAGE` / `SEARCH__MAX_PAGES` | Paging limits | `10` / `3` |
| `SEARCH__MAX_SPEND_USD_PER_RUN` | Hard spend cap per run | `5.0` |
| `SEARCH__COST_PER_CALL_USD` | Cost estimate per search call | `0.0` |
| `SEARCH__CUSTOM_GOOGLE__HEADLESS` | Run the scraper headless | `true` |
| `SEARCH__CUSTOM_GOOGLE__PROXY_URL` | Proxy for the scraper | _(unset)_ |
| `SEARCH__CUSTOM_GOOGLE__MIN_DELAY_S` / `_MAX_DELAY_S` | Human-like delays | `2.0` / `6.0` |
| `SEARCH__CUSTOM_GOOGLE__COOLDOWN_MINUTES` | Cooldown after a block | `30` |
| `SEARCH__CUSTOM_GOOGLE__ACCEPT_CONSENT` | Auto-accept consent walls | `true` |

## Profile (`PROFILE__`)

| Key | Meaning | Default |
| --- | --- | --- |
| `PROFILE__PROVIDER` | `apify` / `playwright` / `none` | `none` |
| `PROFILE__APIFY_TOKEN` / `PROFILE__APIFY_ACTOR_ID` | Apify config | _(unset)_ |
| `PROFILE__PROXY_URL` | Proxy for profile fetches | _(unset)_ |
| `PROFILE__CACHE_TTL_DAYS` | Profile cache lifetime | `7` |
| `PROFILE__TIMEOUT_S` | Per-fetch timeout | `30` |

## Crawl (`CRAWL__`)

| Key | Meaning | Default |
| --- | --- | --- |
| `CRAWL__TIMEOUT_S` | Per-page timeout | `15` |
| `CRAWL__USER_AGENT` | User agent string | `OutreachBot/0.1 (...)` |
| `CRAWL__RESPECT_ROBOTS` | Obey robots.txt | `true` |
| `CRAWL__MAX_PAGES_PER_SITE` | Pages crawled per site | `5` |

## Pipeline (`PIPELINE__`)

| Key | Meaning | Default |
| --- | --- | --- |
| `PIPELINE__MAX_CONCURRENCY` | LangGraph `Send` concurrency cap | `4` |
| `PIPELINE__DEFAULT_THRESHOLD` | Default fit threshold | `60` |
| `PIPELINE__CHECKPOINTER` | `mysql` / `sqlite` / `memory` | `memory` |

## Email (`EMAIL__`)

| Key | Meaning | Default |
| --- | --- | --- |
| `EMAIL__PROVIDER` | `smtp` / `resend` / `console` | `console` |
| `EMAIL__FROM_NAME` / `EMAIL__FROM_ADDRESS` | Sender identity | _(empty)_ |
| `EMAIL__REPLY_TO` | Reply-to address | _(unset)_ |
| `EMAIL__BUSINESS_ADDRESS` | Physical address required in every email | _(empty)_ |
| `EMAIL__UNSUBSCRIBE_BASE_URL` | Base URL for unsubscribe links | _(empty)_ |
| `EMAIL__SMTP_HOST` / `_PORT` / `_USER` / `_PASSWORD` / `_USE_TLS` | SMTP config | _(varies)_ |
| `EMAIL__RESEND_API_KEY` | Resend API key | _(unset)_ |

## Sending (`SENDING__`)

| Key | Meaning | Default |
| --- | --- | --- |
| `SENDING__DAILY_CAP` | Max sends per day | `50` |
| `SENDING__MIN_DELAY_S` / `_MAX_DELAY_S` | Delay between sends | `30` / `120` |
| `SENDING__WINDOW_START` / `_END` | Allowed send window (HH:MM) | `09:00` / `17:00` |
| `SENDING__WEEKDAYS_ONLY` | Send on weekdays only | `true` |
| `SENDING__AUTOSTART_WORKER` | Start the send worker on boot | `false` |

## Tracing (`TRACING__`)

| Key | Meaning | Default |
| --- | --- | --- |
| `TRACING__PROVIDER` | `none` / `langfuse` / `langsmith` | `none` |
| `TRACING__LANGFUSE_PUBLIC_KEY` / `_SECRET_KEY` / `_HOST` | Langfuse config | _(unset)_ |
| `TRACING__LANGSMITH_API_KEY` | LangSmith key | _(unset)_ |

## Frontend

| Key | Meaning | Default |
| --- | --- | --- |
| `VITE_API_BASE_URL` | Backend base URL for the React app (set in `frontend/.env`) | `http://localhost:8000` |
