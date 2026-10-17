"""Turn token counts into dollar costs and accumulate them per run."""

from __future__ import annotations

from pydantic import BaseModel

from outreach.core.errors import BudgetExceededError

_PER_MILLION = 1_000_000


class CostTotals(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    usd: float = 0.0


class CostTracker:
    def __init__(self, *, cost_per_mtok_in: float, cost_per_mtok_out: float) -> None:
        self._in_rate = cost_per_mtok_in
        self._out_rate = cost_per_mtok_out
        self._totals = CostTotals()

    def add(self, input_tokens: int, output_tokens: int) -> float:
        """Record a call and return the dollar cost of that single call."""
        cost = (
            input_tokens / _PER_MILLION * self._in_rate
            + output_tokens / _PER_MILLION * self._out_rate
        )
        self._totals.input_tokens += input_tokens
        self._totals.output_tokens += output_tokens
        self._totals.usd += cost
        return cost

    @property
    def totals(self) -> CostTotals:
        return self._totals


class SearchBudget:
    """Guards the per-run search spend. Free calls (cost 0) never trip it."""

    def __init__(self, max_spend_usd: float) -> None:
        self._max = max_spend_usd
        self._spent = 0.0
        self._calls = 0

    def check(self, cost_per_call_usd: float) -> None:
        """Raise ``BudgetExceededError`` if the next paid call would exceed the cap."""
        if cost_per_call_usd <= 0:
            return
        if self._spent + cost_per_call_usd > self._max:
            raise BudgetExceededError(
                f"Search spend cap ${self._max:.2f} reached "
                f"(spent ${self._spent:.2f}, next call ${cost_per_call_usd:.2f})."
            )

    def record(self, cost_per_call_usd: float) -> None:
        self._spent += max(0.0, cost_per_call_usd)
        self._calls += 1

    @property
    def spent_usd(self) -> float:
        return self._spent

    @property
    def calls(self) -> int:
        return self._calls
