"""Tests for the ``kcolb quote`` adapter (quoter toolkit wrapper + stub)."""

import math

import pytest

from kcolb_cli.adapters import quote


def test_stub_quote_brackets_mid_symmetrically():
    """The stdlib stub places bid/ask symmetrically around mid."""
    result = quote._stub_quote(mid=100.0, spread_bps=200.0, size_pct=0.1)
    assert result["bid"] == pytest.approx(99.0)
    assert result["ask"] == pytest.approx(101.0)
    assert result["mid"] == pytest.approx(100.0)
    assert result["spread_bps"] == pytest.approx(200.0)
    assert result["source"] == "stub"


def test_stub_quote_zero_spread_collapses_to_mid():
    result = quote._stub_quote(mid=50.0, spread_bps=0.0, size_pct=0.1)
    assert result["bid"] == pytest.approx(50.0)
    assert result["ask"] == pytest.approx(50.0)


def test_stub_quote_rejects_nonpositive_mid():
    for bad in (0.0, -1.0, math.nan, math.inf):
        with pytest.raises(ValueError):
            quote._stub_quote(mid=bad, spread_bps=10.0, size_pct=0.1)


def test_stub_quote_rejects_negative_spread():
    with pytest.raises(ValueError):
        quote._stub_quote(mid=100.0, spread_bps=-5.0, size_pct=0.1)


def test_run_happy_path_returns_quote_payload():
    """run() composes a full payload regardless of which backend served it."""
    payload = quote.run(pair="ETH/USDC", mid=2000.0, spread_bps=50.0, size_pct=0.1)
    assert payload["pair"] == "ETH/USDC"
    assert payload["mid"] == pytest.approx(2000.0)
    assert payload["bid"] < payload["mid"] < payload["ask"]
    assert payload["source"] in ("quoter", "stub")
    # bid/ask must straddle mid by exactly half the spread
    half = 2000.0 * (50.0 / 10000) / 2
    assert payload["bid"] == pytest.approx(2000.0 - half)
    assert payload["ask"] == pytest.approx(2000.0 + half)


def test_run_falls_back_to_stub_when_toolkit_missing(monkeypatch):
    """If the quoter import raises, run() must fall back to the labelled stub."""
    def boom():
        raise ImportError("quoter not on path")

    monkeypatch.setattr(quote, "_load_quoter", boom)
    payload = quote.run(pair="DAI/USDC", mid=1.0, spread_bps=20.0, size_pct=0.1)
    assert payload["source"] == "stub"
    assert payload["bid"] < 1.0 < payload["ask"]
