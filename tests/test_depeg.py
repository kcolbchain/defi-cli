"""Tests for the ``kcolb depeg`` adapter (depeg-monitor wrapper + stub)."""

import pytest

from kcolb_cli.adapters import depeg


def test_stub_median_odd_and_even():
    assert depeg._median([1.0]) == 1.0
    assert depeg._median([3.0, 1.0, 2.0]) == 2.0
    assert depeg._median([4.0, 1.0, 3.0, 2.0]) == 2.5


def test_stub_median_empty_raises():
    with pytest.raises(ValueError):
        depeg._median([])


def test_stub_assess_on_peg_is_normal():
    res = depeg._stub_assess(symbol="USDC", peg=1.0, prices=[1.0, 1.0, 1.0])
    assert res["severity"] == "normal"
    assert res["deviation_bps"] == pytest.approx(0.0)
    assert res["consensus_price"] == pytest.approx(1.0)
    assert res["sources_used"] == 3
    assert res["source"] == "stub"


def test_stub_assess_flags_critical_depeg():
    res = depeg._stub_assess(symbol="USDC", peg=1.0, prices=[0.95, 0.94, 0.96])
    assert res["severity"] == "critical"
    assert res["deviation_bps"] < 0  # below peg


def test_stub_assess_warning_tier():
    # ~60 bps below peg → warning (>=50, <100)
    res = depeg._stub_assess(symbol="USDT", peg=1.0, prices=[0.994, 0.994, 0.994])
    assert res["severity"] == "warning"


def test_stub_assess_rejects_bad_peg():
    for bad in (0.0, -1.0):
        with pytest.raises(ValueError):
            depeg._stub_assess(symbol="USDC", peg=bad, prices=[1.0])


def test_stub_assess_rejects_empty_prices():
    with pytest.raises(ValueError):
        depeg._stub_assess(symbol="USDC", peg=1.0, prices=[])


def test_run_happy_path():
    payload = depeg.run(symbol="DAI", peg=1.0, prices=[1.001, 0.999, 1.0])
    assert payload["symbol"] == "DAI"
    assert payload["source"] in ("depeg-monitor", "stub")
    assert payload["severity"] in ("normal", "watch", "warning", "critical")


def test_run_falls_back_to_stub_when_toolkit_missing(monkeypatch):
    def boom():
        raise ImportError("depeg_monitor not on path")

    monkeypatch.setattr(depeg, "_load_consensus", boom)
    payload = depeg.run(symbol="USDC", peg=1.0, prices=[0.90, 0.91, 0.89])
    assert payload["source"] == "stub"
    assert payload["severity"] == "critical"
