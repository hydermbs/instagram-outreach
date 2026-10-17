from __future__ import annotations

import os
from collections.abc import Iterator

import pytest


@pytest.fixture(autouse=True)
def _clean_outreach_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Keep the host's OUTREACH_* env out of settings tests."""
    for key in list(os.environ):
        if key.startswith("OUTREACH_"):
            monkeypatch.delenv(key, raising=False)
    yield
