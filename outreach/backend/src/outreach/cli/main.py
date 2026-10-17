"""Outreach command-line entry point."""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import typer
from sqlalchemy.orm import Session

from outreach.adapters.llm.factory import build_llm
from outreach.adapters.search.factory import build_search
from outreach.config.settings import Settings, get_settings
from outreach.db.base import utc_now_naive
from outreach.db.models.campaign import Campaign
from outreach.db.repositories.campaigns import CampaignRepository
from outreach.db.repositories.runs import RunRepository
from outreach.db.session import get_sessionmaker, session_scope
from outreach.domain.campaign import CampaignConfig
from outreach.graph.builder import build_graph
from outreach.graph.checkpointer import make_checkpointer
from outreach.graph.state import Deps

app = typer.Typer(help="Outreach: lead discovery and personalized outreach.")
campaign_app = typer.Typer(help="Manage campaigns.")
app.add_typer(campaign_app, name="campaign")


@app.command()
def check() -> None:
    """Report configuration problems (missing keys, addresses, etc.)."""
    problems = get_settings().validate_runtime()
    if not problems:
        typer.echo("Configuration OK.")
        return
    typer.echo("Configuration problems:")
    for problem in problems:
        typer.echo(f"  - {problem}")
    raise typer.Exit(code=1)


@app.command()
def config() -> None:
    """Print the active configuration with every secret redacted."""
    typer.echo(json.dumps(get_settings().redacted_dict(), indent=2, default=str))


@campaign_app.command("import")
def import_campaign(file: Path = typer.Argument(..., help="Campaign YAML file")) -> None:
    """Upsert a campaign by name from a YAML file."""
    campaign_config = CampaignConfig.from_yaml(file)
    with session_scope() as session:
        _, created = CampaignRepository(session).upsert_by_name(
            campaign_config.name, **_config_to_fields(campaign_config)
        )
    typer.echo(f"{'Imported' if created else 'Updated'} campaign {campaign_config.name!r}.")


@app.command()
def run(
    campaign: str = typer.Option(..., "--campaign", help="Campaign name"),
    limit: int | None = typer.Option(None, "--limit", help="Cap candidates registered"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Do not persist leads"),
) -> None:
    """Create a run and execute the discovery graph."""
    settings = get_settings()
    campaign_config, run_id = _start_run(settings, campaign, limit=limit, dry_run=dry_run)
    deps = _build_deps(settings, campaign_config, dry_run=dry_run)
    graph = build_graph(deps, checkpointer=make_checkpointer(settings))
    initial = {"campaign": campaign_config, "run_id": run_id, "limit": limit}
    _execute(deps, graph, run_id, initial)


@app.command()
def resume(run_id: int = typer.Argument(..., help="Run id to resume")) -> None:
    """Resume a run from its last checkpoint."""
    settings = get_settings()
    campaign_config, dry_run = _load_run(settings, run_id)
    deps = _build_deps(settings, campaign_config, dry_run=dry_run)
    graph = build_graph(deps, checkpointer=make_checkpointer(settings))
    _execute(deps, graph, run_id, None)


def _execute(deps: Deps, graph: Any, run_id: int, initial: dict[str, Any] | None) -> None:
    thread = {"configurable": {"thread_id": f"run-{run_id}"}}
    try:
        result = graph.invoke(initial, thread)
    except Exception as error:
        _finish_run(run_id, status="error", stats={}, error=str(error))
        deps.search.close()
        raise
    spend = deps.search.spent_usd
    deps.search.close()
    stats = result.get("stats", {})
    _finish_run(run_id, status="completed", stats=stats)
    _print_summary(stats, spend=spend)


def _start_run(
    settings: Settings, campaign: str, *, limit: int | None, dry_run: bool
) -> tuple[CampaignConfig, int]:
    with session_scope(settings) as session:
        row = CampaignRepository(session).get_by_name(campaign)
        if row is None:
            typer.echo(f"No campaign named {campaign!r}. Import it first.")
            raise typer.Exit(code=1)
        campaign_config = _row_to_config(row)
        created = RunRepository(session).create(
            campaign_id=row.id,
            status="running",
            started_at=utc_now_naive(),
            limit_leads=limit,
            dry_run=dry_run,
        )
        return campaign_config, created.id


def _load_run(settings: Settings, run_id: int) -> tuple[CampaignConfig, bool]:
    with session_scope(settings) as session:
        run_row = RunRepository(session).get(run_id)
        if run_row is None:
            typer.echo(f"No run with id {run_id}.")
            raise typer.Exit(code=1)
        row = CampaignRepository(session).get(run_row.campaign_id)
        if row is None:
            typer.echo(f"Run {run_id} has no campaign.")
            raise typer.Exit(code=1)
        return _row_to_config(row), run_row.dry_run


def _finish_run(
    run_id: int, *, status: str, stats: dict[str, Any], error: str | None = None
) -> None:
    with session_scope() as session:
        run_row = RunRepository(session).get(run_id)
        if run_row is None:
            return
        run_row.status = status
        run_row.stats = stats
        run_row.finished_at = utc_now_naive()
        run_row.error = error


def _build_deps(settings: Settings, campaign_config: CampaignConfig, *, dry_run: bool) -> Deps:
    llm = build_llm(settings) if campaign_config.use_llm_expansion else None
    factory = _rollback_scope if dry_run else session_scope
    return Deps(
        settings=settings,
        session_factory=lambda: factory(settings),
        search=build_search(settings),
        llm=llm,
    )


@contextmanager
def _rollback_scope(settings: Settings | None = None) -> Iterator[Session]:
    """Session that always rolls back, for --dry-run (counts without persistence)."""
    session = get_sessionmaker(settings)()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


def _print_summary(stats: dict[str, Any], *, spend: float) -> None:
    rows = [
        ("queries", stats.get("queries", 0)),
        ("pages", stats.get("pages_fetched", 0)),
        ("handles found", stats.get("candidates", 0)),
        ("new", stats.get("new", 0)),
        ("duplicates", stats.get("duplicate", 0)),
        ("do-not-contact", stats.get("dnc", 0)),
        ("spend (USD)", f"{spend:.4f}"),
    ]
    typer.echo("Run summary")
    for label, value in rows:
        typer.echo(f"  {label:<16}{value}")


def _config_to_fields(campaign_config: CampaignConfig) -> dict[str, Any]:
    return {
        "niche": campaign_config.niche,
        "region": campaign_config.region,
        "offer": campaign_config.offer.model_dump(),
        "tone": campaign_config.tone,
        "query_templates": campaign_config.query_templates,
        "criteria": campaign_config.criteria.model_dump(),
        "threshold": campaign_config.threshold,
        "daily_cap": campaign_config.daily_cap,
        "channels": [channel.value for channel in campaign_config.channels],
        "language": campaign_config.language,
        "use_llm_expansion": campaign_config.use_llm_expansion,
        "max_queries": campaign_config.max_queries,
        "allow_non_instagram_queries": campaign_config.allow_non_instagram_queries,
        "active": True,
    }


def _row_to_config(row: Campaign) -> CampaignConfig:
    return CampaignConfig.model_validate(
        {
            "name": row.name,
            "niche": row.niche,
            "region": row.region,
            "offer": row.offer,
            "tone": row.tone,
            "query_templates": row.query_templates,
            "criteria": row.criteria,
            "threshold": row.threshold,
            "daily_cap": row.daily_cap,
            "channels": row.channels,
            "language": row.language,
            "use_llm_expansion": row.use_llm_expansion,
            "max_queries": row.max_queries,
            "allow_non_instagram_queries": row.allow_non_instagram_queries,
        }
    )


if __name__ == "__main__":
    app()
