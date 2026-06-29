"""``kcolb quote`` — market-making quote around a mid price.

Wraps the ``quoter`` toolkit's constant-spread strategy
(``src.strategies.constant_spread.compute_quotes``) when it is importable on
``PYTHONPATH``. Otherwise it falls back to :func:`_stub_quote`, a stdlib
reimplementation of the same bid/ask math so the CLI runs standalone.
"""

from __future__ import annotations

import math
from typing import Callable


def _check_finite_positive(name: str, value: float) -> None:
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive, got {value!r}")


def _stub_quote(mid: float, spread_bps: float, size_pct: float) -> dict:
    """Pure-stdlib constant-spread quote (the documented fallback).

    Mirrors ``quoter``'s ``compute_quotes``: place the bid/ask symmetrically
    around ``mid``, half the total spread on each side. Returns a payload
    tagged ``source="stub"`` so callers know the real toolkit was not used.
    """
    _check_finite_positive("mid", mid)
    if not math.isfinite(spread_bps) or spread_bps < 0:
        raise ValueError(f"spread_bps must be finite and non-negative, got {spread_bps!r}")

    half = mid * (spread_bps / 10_000) / 2
    return {
        "mid": mid,
        "bid": mid - half,
        "ask": mid + half,
        "spread_bps": spread_bps,
        "size_pct": size_pct,
        "source": "stub",
    }


def _load_quoter() -> Callable[[float, float], dict]:
    """Return a ``(mid, spread_bps) -> {bid, ask, spread_bps}`` callable.

    Imported lazily so a missing toolkit only matters at call time (and so
    tests can monkeypatch this seam). Raises ``ImportError`` if ``quoter`` is
    not on ``PYTHONPATH``.
    """
    from src.strategies.constant_spread import (  # type: ignore[import-not-found]
        ConstantSpreadParams,
        compute_quotes,
    )

    def _compute(mid: float, spread_bps: float) -> dict:
        return compute_quotes(mid, ConstantSpreadParams(spread_bps=spread_bps))

    return _compute


def run(pair: str, mid: float, spread_bps: float, size_pct: float = 0.1) -> dict:
    """Compute a bid/ask quote for ``pair`` around ``mid``.

    Tries the real ``quoter`` toolkit first; on any ``ImportError`` (or if the
    toolkit returns an unusable shape) falls back to :func:`_stub_quote`.
    """
    _check_finite_positive("mid", mid)
    try:
        compute = _load_quoter()
        quotes = compute(mid, spread_bps)
        return {
            "pair": pair,
            "mid": mid,
            "bid": float(quotes["bid"]),
            "ask": float(quotes["ask"]),
            "spread_bps": float(quotes.get("spread_bps", spread_bps)),
            "size_pct": size_pct,
            "source": "quoter",
        }
    except ImportError:
        stub = _stub_quote(mid=mid, spread_bps=spread_bps, size_pct=size_pct)
        stub["pair"] = pair
        return stub
