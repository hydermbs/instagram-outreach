"""Typed application settings.

Every externally configurable value lives here as a nested pydantic-settings
model. Env prefix is ``OUTREACH_`` with ``__`` as the nested delimiter, e.g.
``OUTREACH_LLM__API_KEY`` populates ``Settings.llm.api_key``.

Nothing here should carry a real key, host, or address as a default.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from typing import Annotated, Any, Literal
from urllib.parse import quote_plus

from pydantic import BaseModel, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def _redact(value: Any) -> Any:
    """Recursively replace every SecretStr with ``"***"`` (set) or ``None`` (unset)."""
    if isinstance(value, SecretStr):
        return "***" if value.get_secret_value() else None
    if isinstance(value, BaseModel):
        return {name: _redact(field_value) for name, field_value in value}
    if isinstance(value, list):
        return [_redact(item) for item in value]
    if isinstance(value, dict):
        return {key: _redact(item) for key, item in value.items()}
    return value


class DbSettings(BaseModel):
    url: str | None = None
    host: str = "localhost"
    port: int = 3306
    user: str = "outreach"
    password: SecretStr = SecretStr("")
    name: str = "outreach"
    pool_size: int = 5
    echo: bool = False

    @property
    def sqlalchemy_url(self) -> str:
        """Full SQLAlchemy URL. ``DB__URL`` wins; otherwise build from parts."""
        if self.url:
            return self.url
        user = quote_plus(self.user)
        password = quote_plus(self.password.get_secret_value())
        credentials = f"{user}:{password}@" if password else f"{user}@"
        return f"mysql+pymysql://{credentials}{self.host}:{self.port}/{self.name}?charset=utf8mb4"


class LlmSettings(BaseModel):
    provider: Literal["anthropic", "openai", "openai_compatible"] = "anthropic"
    api_key: SecretStr | None = None
    model: str = ""
    base_url: str | None = None
    temperature: float = 0.7
    timeout_s: float = 30.0
    max_retries: int = 3
    max_output_tokens: int = 1024
    cost_per_mtok_in: float = 0.0
    cost_per_mtok_out: float = 0.0


class CustomGoogleSettings(BaseModel):
    headless: bool = True
    proxy_url: str | None = None
    min_delay_s: float = 2.0
    max_delay_s: float = 6.0
    cooldown_minutes: int = 30
    accept_consent: bool = True


class SearchSettings(BaseModel):
    # NoDecode: let the validator split the comma string instead of JSON-decoding it.
    providers: Annotated[list[str], NoDecode] = Field(default_factory=lambda: ["serper"])
    serper_api_key: SecretStr | None = None
    serpapi_api_key: SecretStr | None = None
    country: str = "us"
    language: str = "en"
    results_per_page: int = 10
    max_pages: int = 3
    max_spend_usd_per_run: float = 5.0
    cost_per_call_usd: float = 0.0
    custom_google: CustomGoogleSettings = Field(default_factory=CustomGoogleSettings)

    @field_validator("providers", mode="before")
    @classmethod
    def _split_providers(cls, value: Any) -> Any:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


class ProfileSettings(BaseModel):
    provider: Literal["apify", "playwright", "none"] = "none"
    apify_token: SecretStr | None = None
    apify_actor_id: str = ""
    proxy_url: str | None = None
    cache_ttl_days: int = 7
    timeout_s: float = 30.0


class CrawlSettings(BaseModel):
    timeout_s: float = 15.0
    user_agent: str = "OutreachBot/0.1 (+https://example.com/bot)"
    respect_robots: bool = True
    max_pages_per_site: int = 5


class PipelineSettings(BaseModel):
    max_concurrency: int = 4
    default_threshold: int = 60
    checkpointer: Literal["mysql", "sqlite", "memory"] = "memory"


class EmailSettings(BaseModel):
    provider: Literal["smtp", "resend", "console"] = "console"
    from_name: str = ""
    from_address: str = ""
    reply_to: str | None = None
    business_address: str = ""
    unsubscribe_base_url: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: SecretStr | None = None
    smtp_use_tls: bool = True
    resend_api_key: SecretStr | None = None


class SendingSettings(BaseModel):
    daily_cap: int = 50
    min_delay_s: float = 30.0
    max_delay_s: float = 120.0
    window_start: str = "09:00"
    window_end: str = "17:00"
    weekdays_only: bool = True
    autostart_worker: bool = False


class TracingSettings(BaseModel):
    provider: Literal["none", "langfuse", "langsmith"] = "none"
    langfuse_public_key: SecretStr | None = None
    langfuse_secret_key: SecretStr | None = None
    langfuse_host: str | None = None
    langsmith_api_key: SecretStr | None = None


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="OUTREACH_",
        env_nested_delimiter="__",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: Literal["dev", "test", "prod", "demo"] = "dev"
    log_level: str = "INFO"
    secret_key: SecretStr = SecretStr("changeme")
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173"]
    )
    timezone: str = "UTC"
    prompts_dir: str = "prompts"

    db: DbSettings = Field(default_factory=DbSettings)
    llm: LlmSettings = Field(default_factory=LlmSettings)
    search: SearchSettings = Field(default_factory=SearchSettings)
    profile: ProfileSettings = Field(default_factory=ProfileSettings)
    crawl: CrawlSettings = Field(default_factory=CrawlSettings)
    pipeline: PipelineSettings = Field(default_factory=PipelineSettings)
    email: EmailSettings = Field(default_factory=EmailSettings)
    sending: SendingSettings = Field(default_factory=SendingSettings)
    tracing: TracingSettings = Field(default_factory=TracingSettings)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_cors(cls, value: Any) -> Any:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    def redacted_dict(self) -> dict[str, Any]:
        """Settings with every secret masked. The only form safe to log or return."""
        return {name: _redact(value) for name, value in self}

    def validate_runtime(self) -> list[str]:
        """Human-readable configuration problems. Never raises."""
        problems: list[str] = []
        problems.extend(self._llm_problems())
        problems.extend(self._search_problems())
        problems.extend(self._email_problems())
        problems.extend(self._tracing_problems())
        return problems

    def _llm_problems(self) -> list[str]:
        problems: list[str] = []
        if not self.llm.model:
            problems.append("LLM__MODEL is not set.")
        if self.llm.provider in ("anthropic", "openai") and not self.llm.api_key:
            problems.append(f"LLM__API_KEY is required for provider '{self.llm.provider}'.")
        if self.llm.provider == "openai_compatible" and not self.llm.base_url:
            problems.append("LLM__BASE_URL is required for provider 'openai_compatible'.")
        return problems

    def _search_problems(self) -> list[str]:
        required_key = {
            "serper": self.search.serper_api_key,
            "serpapi": self.search.serpapi_api_key,
        }
        if not self.search.providers:
            return ["SEARCH__PROVIDERS lists no providers."]
        return [
            f"SEARCH provider '{provider}' needs its API key set."
            for provider in self.search.providers
            if provider in required_key and not required_key[provider]
        ]

    def _email_problems(self) -> list[str]:
        if self.email.provider == "console":
            return []
        problems: list[str] = []
        if not self.email.from_address:
            problems.append("EMAIL__FROM_ADDRESS is required when sending real email.")
        if not self.email.business_address:
            problems.append("EMAIL__BUSINESS_ADDRESS is required for compliant email.")
        if self.email.provider == "smtp" and not self.email.smtp_host:
            problems.append("EMAIL__SMTP_HOST is required for provider 'smtp'.")
        if self.email.provider == "resend" and not self.email.resend_api_key:
            problems.append("EMAIL__RESEND_API_KEY is required for provider 'resend'.")
        return problems

    def _tracing_problems(self) -> list[str]:
        if self.tracing.provider == "langfuse" and not (
            self.tracing.langfuse_public_key and self.tracing.langfuse_secret_key
        ):
            return ["TRACING langfuse keys are required for provider 'langfuse'."]
        if self.tracing.provider == "langsmith" and not self.tracing.langsmith_api_key:
            return ["TRACING__LANGSMITH_API_KEY is required for provider 'langsmith'."]
        return []


_override: Settings | None = None


@lru_cache
def _load_settings() -> Settings:
    return Settings()


def get_settings() -> Settings:
    """Cached settings accessor. Returns the active override inside tests."""
    if _override is not None:
        return _override
    return _load_settings()


@contextmanager
def override_settings(settings: Settings) -> Iterator[Settings]:
    """Swap the active settings instance for the duration of a test block."""
    global _override
    previous = _override
    _override = settings
    try:
        yield settings
    finally:
        _override = previous
