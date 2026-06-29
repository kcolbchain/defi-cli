"""Tests for the ``kcolb gas`` adapter (gas-oracle wrapper + stub).

gas-oracle is a TypeScript toolkit, so there is no importable Python module.
The adapter therefore always serves the documented stub here, but the public
contract (``run`` shape, chain validation) is what the CLI depends on.
"""

import math

import pytest

from kcolb_cli.adapters import gas


def test_known_chains_listed():
    assert {"arbitrum", "optimism", "base", "scroll"} <= set(gas.CHAINS)


def test_stub_predict_shape_and_bounds():
    pred = gas._stub_predict(chain="arbitrum", blocks=10)
    assert pred["chain"] == "arbitrum"
    assert pred["blocks_ahead"] == 10
    assert pred["gas_price_gwei"] > 0
    assert pred["blob_fee_gwei"] > 0
    assert 0.0 <= pred["confidence"] <= 1.0
    assert pred["source"] == "stub"


def test_stub_predict_confidence_decays_with_horizon():
    """Further-out predictions are less confident."""
    near = gas._stub_predict(chain="base", blocks=5)
    far = gas._stub_predict(chain="base", blocks=30)
    assert near["confidence"] > far["confidence"]


def test_stub_predict_rejects_unknown_chain():
    with pytest.raises(ValueError):
        gas._stub_predict(chain="dogechain", blocks=10)


def test_stub_predict_rejects_nonpositive_blocks():
    for bad in (0, -3):
        with pytest.raises(ValueError):
            gas._stub_predict(chain="optimism", blocks=bad)


def test_run_happy_path():
    payload = gas.run(chain="scroll", blocks=12)
    assert payload["chain"] == "scroll"
    assert payload["blocks_ahead"] == 12
    assert payload["source"] in ("gas-oracle", "stub")
    assert math.isfinite(payload["gas_price_gwei"])
