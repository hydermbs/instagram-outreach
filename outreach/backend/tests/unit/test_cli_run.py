from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import ClassVar

import pytest
from typer.testing import CliRunner

import outreach.cli.main as cli
from outreach.adapters.search.base import SearchPage, SearchProvider, SearchResult
from outreach.adapters.search.fallback import FallbackSearchProvider
from outreach.cli.main import app
from outreach.config.settings import Settings, override_settings
from outreach.db.models import Base
from outreach.db.session import get_engine

PROMPTS_DIR = Path(__file__).parents[3] / "prompts"
EXAMPLE_YAML = Path(__file__).parents[3] / "campaigns" / "example.yaml"
CAMPAIGN_NAME = "Yoga teachers - Pacific Northwest"


class _AnyQueryFake(SearchProvider):
    """Returns the same two profiles for every query."""

    name: ClassVar[str] = "anyfake"

    def search(
        self, query: str, *, page: int = 1, num: int = 10,
        country: str | None = None, language: str | None = None,
    ) -> SearchPage:
        if page > 1:
            return SearchPage(query=query, page=page, provider=self.name, results=[])
        return SearchPage(
            query=query, page=page, provider=self.name,
            results=[
                SearchResult(title="a", url="https://www.instagram.com/jane.yoga/"),
                SearchResult(title="b", url="https://www.instagram.com/portland.flow/"),
            ],
        )


@pytest.fixture
def settings(tmp_path: Path) -> Iterator[Settings]:
    db_url = f"sqlite:///{tmp_path / 'cli.sqlite'}"
    configured = Settings(
        prompts_dir=str(PROMPTS_DIR),
        pipeline={"checkpointer": "memory"},
        db={"url": db_url},
        search={"max_pages": 1},
    )
    with override_settings(configured):
        Base.metadata.create_all(get_engine(configured))
        yield configured


@pytest.fixture
def _fake_search(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        cli, "build_search", lambda _settings: FallbackSearchProvider([_AnyQueryFake()])
    )


def test_import_then_run(settings: Settings, _fake_search: None) -> None:
    runner = CliRunner()

    imported = runner.invoke(app, ["campaign", "import", str(EXAMPLE_YAML)])
    assert imported.exit_code == 0, imported.output
    assert "Imported" in imported.output

    result = runner.invoke(app, ["run", "--campaign", CAMPAIGN_NAME])
    assert result.exit_code == 0, result.output
    assert "Run summary" in result.output
    assert "new" in result.output


def test_run_unknown_campaign_exits_nonzero(settings: Settings, _fake_search: None) -> None:
    result = CliRunner().invoke(app, ["run", "--campaign", "does-not-exist"])
    assert result.exit_code == 1
    assert "No campaign named" in result.output
