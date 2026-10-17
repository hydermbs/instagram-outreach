"""Build the configured LangGraph checkpointer.

``memory`` and ``sqlite`` are verified offline. ``mysql`` uses the community
``langgraph-checkpoint-mysql`` package; it manages its own tables via ``setup()``
so no Alembic migration is needed, and must be verified against a real MySQL.
"""

from __future__ import annotations

import sqlite3
from typing import Any, cast

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver

from outreach.config.settings import Settings
from outreach.core.errors import ConfigError

# No dedicated path setting exists; a file in the working directory lets the
# `resume` command reach checkpoints written by a previous `run` process.
SQLITE_CHECKPOINT_PATH = "graph_checkpoints.sqlite"


def make_checkpointer(settings: Settings) -> BaseCheckpointSaver[Any]:
    kind = settings.pipeline.checkpointer
    if kind == "memory":
        return MemorySaver()
    if kind == "sqlite":
        connection = sqlite3.connect(SQLITE_CHECKPOINT_PATH, check_same_thread=False)
        saver = SqliteSaver(connection)
        saver.setup()
        return saver
    if kind == "mysql":
        return _mysql_checkpointer(settings)
    raise ConfigError(f"Unknown PIPELINE__CHECKPOINTER '{kind}'.")


def _mysql_checkpointer(settings: Settings) -> BaseCheckpointSaver[Any]:
    try:
        from langgraph.checkpoint.mysql.pymysql import PyMySQLSaver
    except ImportError as error:
        raise ConfigError(
            "PIPELINE__CHECKPOINTER=mysql requires the 'langgraph-checkpoint-mysql' "
            "package. Install it, or use 'sqlite' or 'memory'."
        ) from error
    context = PyMySQLSaver.from_conn_string(settings.db.sqlalchemy_url)
    saver = context.__enter__()
    saver.setup()
    # Keep the context alive for the process lifetime; CLI commands are short-lived.
    saver._outreach_context = context  # noqa: SLF001
    return cast("BaseCheckpointSaver[Any]", saver)
