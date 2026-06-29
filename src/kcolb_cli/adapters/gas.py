"""``kcolb gas`` — predict near-future L2 gas cost.

The ``gas-oracle`` toolkit is written in TypeScript, so there is no importable
Python module to wrap; this adapter therefore always serves the documented
stub (:func:`_stub_predict`). The ``_load_gas_oracle`` seam is kept so the
adapter matches its siblings and can pick up a future Python binding without a
CLI change. The stub reproduces gas-oracle's documented output shape
(``gasPrice``, ``blobFee``, ``confidence``, ``blocksAhead``) using a small
deterministic model: a per-chain baseline gas price plus a confidence that
decays with the prediction horizon.
"""

from __future__ import annotations

import math
from typing import Callable

# Chains gas-oracle supports, with an indicative baseline L2 gas price (gwei)
# and the EIP-4844 blob-fee driver. These are illustrative constants for the
# stub, not a live feed.
CHAINS: dict[str, dict[str, float]] = {
    "arbitrum": {"base_gas_gwei": 0.012, "blob_fee_gwei": 25.0},
    "optimism": {"base_gas_gwei": 0.015, "blob_fee_gwei": 25.0},
    "base": {"base_gas_gwei": 0.014, "blob_fee_gwei": 25.0},
    "scroll": {"base_gas_gwei": 0.020, "blob_fee_gwei": 25.0},
}


def _stub_predict(chain: str, blocks: int) -> dict:
    """Pure-stdlib gas prediction (the documented fallback).

    Confidence decays smoothly with the horizon (1.0 at the current block,
    asymptotically lower further out) and the predicted gas price drifts up a
    little with the horizon, mimicking blob-fee uncertainty.
    """
    if chain not in CHAINS:
        raise ValueError(f"unknown chain {chain!r}; choose one of {sorted(CHAINS)}")
    if not isinstance(blocks, int) or blocks <= 0:
        raise ValueError(f"blocks must be a positive integer, got {blocks!r}")

    params = CHAINS[chain]
    # Confidence: 1 / (1 + horizon/15) — halves roughly every 15 blocks.
    confidence = round(1.0 / (1.0 + blocks / 15.0), 4)
    # Predicted gas drifts up ~1% per block of horizon (capped softly by the model).
    gas_price = round(params["base_gas_gwei"] * (1.0 + 0.01 * blocks), 6)
    return {
        "chain": chain,
        "blocks_ahead": blocks,
        "gas_price_gwei": gas_price,
        "blob_fee_gwei": params["blob_fee_gwei"],
        "confidence": confidence,
        "source": "stub",
    }


def _load_gas_oracle() -> Callable[[str, int], dict]:
    """Seam for a future Python binding to gas-oracle.

    None ships today (the toolkit is TypeScript), so this always raises
    ``ImportError`` and :func:`run` falls back to the stub. Kept so the adapter
    is symmetric with its siblings and easy to upgrade later.
    """
    raise ImportError("gas-oracle has no Python binding; using stub")


def run(chain: str, blocks: int) -> dict:
    """Predict L2 gas cost for ``chain`` ``blocks`` ahead.

    Validates ``chain`` up front (so a typo is a clean user error) then tries
    the real toolkit, falling back to :func:`_stub_predict` on ``ImportError``.
    """
    if chain not in CHAINS:
        raise ValueError(f"unknown chain {chain!r}; choose one of {sorted(CHAINS)}")
    try:
        predict = _load_gas_oracle()
        result = predict(chain, blocks)
        result.setdefault("source", "gas-oracle")
        return result
    except ImportError:
        return _stub_predict(chain=chain, blocks=blocks)
