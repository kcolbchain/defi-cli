"""``kcolb`` — argparse front-end composing the kcolbchain DeFi toolkits.

Zero-framework: Python stdlib + argparse only. Each subcommand delegates to a
small adapter in :mod:`kcolb_cli.adapters` that wraps a sibling toolkit (or a
documented stub). Every command supports ``--json`` for machine-readable
output; without it, a compact human-readable summary is printed.

Exit codes:
    0  success
    1  user/runtime error (bad input, validation failure)
    2  no subcommand given (usage printed)
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from . import __version__
from .adapters import depeg as depeg_adapter
from .adapters import gas as gas_adapter
from .adapters import quote as quote_adapter


def _parse_prices(raw: str) -> list[float]:
    """Parse a comma-separated price list into floats, rejecting junk."""
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if not parts:
        raise ValueError("no prices given")
    try:
        return [float(p) for p in parts]
    except ValueError as exc:
        raise ValueError(f"invalid price in {raw!r}: {exc}") from exc


def _emit(payload: dict, as_json: bool, lines: list[str]) -> None:
    """Print ``payload`` as JSON, or the human-readable ``lines`` otherwise."""
    if as_json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        for line in lines:
            print(line)


def _cmd_quote(args: argparse.Namespace) -> int:
    payload = quote_adapter.run(
        pair=args.pair, mid=args.mid, spread_bps=args.spread_bps, size_pct=args.size_pct
    )
    _emit(
        payload,
        args.json,
        [
            f"pair:       {payload['pair']}",
            f"mid:        {payload['mid']}",
            f"bid:        {payload['bid']}",
            f"ask:        {payload['ask']}",
            f"spread_bps: {payload['spread_bps']}",
            f"(source: {payload['source']})",
        ],
    )
    return 0


def _cmd_gas(args: argparse.Namespace) -> int:
    payload = gas_adapter.run(chain=args.chain, blocks=args.blocks)
    _emit(
        payload,
        args.json,
        [
            f"chain:          {payload['chain']}",
            f"blocks_ahead:   {payload['blocks_ahead']}",
            f"gas_price_gwei: {payload['gas_price_gwei']}",
            f"blob_fee_gwei:  {payload['blob_fee_gwei']}",
            f"confidence:     {payload['confidence']}",
            f"(source: {payload['source']})",
        ],
    )
    return 0


def _cmd_depeg(args: argparse.Namespace) -> int:
    prices = _parse_prices(args.prices)
    payload = depeg_adapter.run(symbol=args.symbol, peg=args.peg, prices=prices)
    _emit(
        payload,
        args.json,
        [
            f"symbol:          {payload['symbol']}",
            f"peg:             {payload['peg']}",
            f"consensus_price: {payload['consensus_price']}",
            f"deviation_bps:   {payload['deviation_bps']}",
            f"severity:        {payload['severity']}",
            f"sources_used:    {payload['sources_used']}",
            f"(source: {payload['source']})",
        ],
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level ``kcolb`` parser with its subcommands."""
    parser = argparse.ArgumentParser(
        prog="kcolb",
        description="kcolb — one CLI composing the kcolbchain DeFi toolkits.",
        epilog="Each subcommand wraps a sibling toolkit when importable, else a labelled stub.",
    )
    parser.add_argument("--version", action="version", version=f"kcolb {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="<command>")

    # quote — quoter
    p_quote = sub.add_parser("quote", help="bid/ask quote around a mid price (quoter)")
    p_quote.add_argument("--pair", required=True, help="trading pair, e.g. ETH/USDC")
    p_quote.add_argument("--mid", type=float, required=True, help="mid price")
    p_quote.add_argument(
        "--spread-bps", type=float, default=200.0, help="total spread in basis points (default 200)"
    )
    p_quote.add_argument(
        "--size-pct", type=float, default=0.1, help="order size as fraction of balance (default 0.1)"
    )
    p_quote.add_argument("--json", action="store_true", help="emit JSON")
    p_quote.set_defaults(func=_cmd_quote)

    # gas — gas-oracle
    p_gas = sub.add_parser("gas", help="predict L2 gas cost N blocks ahead (gas-oracle)")
    p_gas.add_argument(
        "--chain", required=True, help=f"L2 chain: {', '.join(sorted(gas_adapter.CHAINS))}"
    )
    p_gas.add_argument("--blocks", type=int, default=10, help="prediction horizon in blocks (default 10)")
    p_gas.add_argument("--json", action="store_true", help="emit JSON")
    p_gas.set_defaults(func=_cmd_gas)

    # depeg — depeg-monitor
    p_depeg = sub.add_parser("depeg", help="stablecoin depeg assessment (depeg-monitor)")
    p_depeg.add_argument("--symbol", required=True, help="stablecoin symbol, e.g. USDC")
    p_depeg.add_argument("--peg", type=float, default=1.0, help="target peg (default 1.0)")
    p_depeg.add_argument(
        "--prices", required=True, help="comma-separated venue prices, e.g. 0.999,1.0,1.001"
    )
    p_depeg.add_argument("--json", action="store_true", help="emit JSON")
    p_depeg.set_defaults(func=_cmd_depeg)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point. Returns a process exit code (does not call ``sys.exit``)."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if not getattr(args, "command", None):
        parser.print_help(sys.stderr)
        return 2

    try:
        return args.func(args)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def entrypoint() -> None:
    """console_scripts shim: run :func:`main` and propagate the exit code."""
    sys.exit(main())


if __name__ == "__main__":
    entrypoint()
