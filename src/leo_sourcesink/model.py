"""Annual intact-record source-sink bookkeeping."""

from __future__ import annotations

from dataclasses import dataclass
from math import exp, isfinite, log, log1p
from typing import Sequence


def logistic(z: float) -> float:
    """Stable logistic transform from an unconstrained coordinate to ``(0, 1)``."""

    if not isfinite(z):
        raise ValueError("z must be finite")
    if z >= 0.0:
        return 1.0 / (1.0 + exp(-z))
    value = exp(z)
    return value / (1.0 + value)


def inverse_logistic(q: float) -> float:
    if not isfinite(q) or not 0.0 < q < 1.0:
        raise ValueError("q must be finite and strictly inside (0, 1)")
    return log(q) - log1p(-q)


def annual_rate(q: float) -> float:
    if not isfinite(q) or not 0.0 < q < 1.0:
        raise ValueError("q must be finite and strictly inside (0, 1)")
    return -log1p(-q)


@dataclass(frozen=True)
class Transition:
    opening_count: tuple[float, ...]
    insertion_count: tuple[float, ...]
    exposure_count: tuple[float, ...]
    exit_count: tuple[float, ...]
    closing_count: tuple[float, ...]
    ledger_residual_count: tuple[float, ...]


def annual_transition(
    opening_count: Sequence[float],
    insertion_count: Sequence[float],
    q: float | Sequence[float],
    *,
    exposure_weight: float = 0.5,
) -> Transition:
    """Apply the publication model for one annual step.

    ``I(t+1) = I(t) + A(t+1) - q [I(t) + w A(t+1)]``.
    """

    opening = tuple(float(value) for value in opening_count)
    inserted = tuple(float(value) for value in insertion_count)
    if len(opening) != len(inserted) or not opening:
        raise ValueError("opening and insertion vectors must be nonempty and aligned")
    if not 0.0 <= exposure_weight <= 1.0:
        raise ValueError("exposure weight must lie in [0, 1]")
    if isinstance(q, (int, float)):
        q_values = tuple(float(q) for _ in opening)
    else:
        q_values = tuple(float(value) for value in q)
    if len(q_values) != len(opening):
        raise ValueError("exit-fraction vector is not aligned")
    if any(not isfinite(value) or value < 0.0 for value in opening + inserted):
        raise ValueError("state and insertion values must be finite and nonnegative")
    if any(not isfinite(value) or not 0.0 <= value < 1.0 for value in q_values):
        raise ValueError("exit fractions must be finite and in [0, 1)")

    exposure = tuple(
        state + exposure_weight * addition
        for state, addition in zip(opening, inserted, strict=True)
    )
    exits = tuple(
        fraction * exposed
        for fraction, exposed in zip(q_values, exposure, strict=True)
    )
    closing = tuple(
        state + addition - removed
        for state, addition, removed in zip(opening, inserted, exits, strict=True)
    )
    if any(value < 0.0 or not isfinite(value) for value in closing):
        raise ValueError("annual transition produced an invalid closing state")
    ledger = tuple(
        close - state - addition + removed
        for close, state, addition, removed in zip(
            closing, opening, inserted, exits, strict=True
        )
    )
    return Transition(opening, inserted, exposure, exits, closing, ledger)
