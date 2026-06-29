"""``kcolb depeg`` — multi-source stablecoin depeg assessment.

Wraps the ``depeg-monitor`` toolkit's pure consensus layer
(``depeg_monitor.consensus``) when it is importable on ``PYTHONPATH``.
Otherwise it falls back to :func:`_stub_assess`, a stdlib reimplementation of
the median-consensus + basis-point severity model so the CLI runs standalone.

Severity tiers mirror depeg-monitor's defaults (deviation from peg, in bps):
``normal`` (<25) < ``watch`` (<50) < ``warning`` (<100) < ``critical`` (>=100).
"""

from __future__ import annotations

import math
from typing import Callable, Sequence

# Default basis-point thresholds, matching depeg-monitor's ConsensusThresholds.
WATCH_BPS = 25.0
WARNING_BPS = 50.0
CRITICAL_BPS = 100.0


def _median(values: Sequence[float]) -> float:
    """Median of a non-empty sequence (stdlib, no numpy)."""
    ordered = sorted(values)
    n = len(ordered)
    if n == 0:
        raise ValueError("cannot take the median of an empty sequence")
    mid = n // 2
    if n % 2 == 1:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def _classify(abs_bps: float) -> str:
    if abs_bps >= CRITICAL_BPS:
        return "critical"
    if abs_bps >= WARNING_BPS:
        return "warning"
    if abs_bps >= WATCH_BPS:
        return "watch"
    return "normal"


def _stub_assess(symbol: str, peg: float, prices: Sequence[float]) -> dict:
    """Pure-stdlib consensus + severity assessment (the documented fallback)."""
    if not math.isfinite(peg) or peg <= 0:
        raise ValueError(f"peg must be finite and positive, got {peg!r}")
    if not prices:
        raise ValueError("at least one price reading is required")

    consensus = _median(prices)
    deviation_bps = (consensus - peg) / peg * 10_000
    severity = _classify(abs(deviation_bps))
    return {
        "symbol": symbol,
        "peg": peg,
        "consensus_price": consensus,
        "deviation_bps": round(deviation_bps, 4),
        "severity": severity,
        "sources_used": len(prices),
        "source": "stub",
    }


def _load_consensus() -> Callable[[str, float, Sequence[float]], dict]:
    """Return a ``(symbol, peg, prices) -> payload`` callable backed by depeg-monitor.

    Imported lazily so a missing toolkit only matters at call time (and so
    tests can monkeypatch this seam). Raises ``ImportError`` if the
    ``depeg_monitor`` package is not on ``PYTHONPATH``.
    """
    from depeg_monitor.consensus import (  # type: ignore[import-not-found]
        SourceReading,
        compute_consensus,
    )

    def _assess(symbol: str, peg: float, prices: Sequence[float]) -> dict:
        readings = [SourceReading(f"src{i}", float(p)) for i, p in enumerate(prices)]
        result = compute_consensus(symbol, peg, readings)
        return {
            "symbol": symbol,
            "peg": peg,
            "consensus_price": float(result.consensus_price),
            "deviation_bps": round(float(result.deviation_bps), 4),
            "severity": result.severity.label,
            "sources_used": int(result.sources_used),
            "source": "depeg-monitor",
        }

    return _assess


def run(symbol: str, peg: float, prices: Sequence[float]) -> dict:
    """Assess depeg risk for ``symbol`` from a list of venue ``prices``.

    Tries the real ``depeg-monitor`` toolkit first; on any ``ImportError``
    falls back to :func:`_stub_assess`.
    """
    if not math.isfinite(peg) or peg <= 0:
        raise ValueError(f"peg must be finite and positive, got {peg!r}")
    if not prices:
        raise ValueError("at least one price reading is required")
    try:
        assess = _load_consensus()
        return assess(symbol, peg, prices)
    except ImportError:
        return _stub_assess(symbol=symbol, peg=peg, prices=prices)
