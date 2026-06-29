# defi-cli
[![repo](https://img.shields.io/badge/repo-defi--cli-blue)](https://github.com/kcolbchain/defi-cli)

`kcolb` — one convenience CLI that composes the kcolbchain DeFi toolkits. By [kcolbchain](https://kcolbchain.com) (est. 2015).

## What's in the box

A single zero-framework command, `kcolb`, with one subcommand per sibling toolkit:

| Subcommand | Wraps | Does |
|---|---|---|
| `kcolb quote` | [`quoter`](https://github.com/kcolbchain/quoter) | bid/ask quote around a mid price (constant spread) |
| `kcolb gas` | [`gas-oracle`](https://github.com/kcolbchain/gas-oracle) | predict L2 gas cost N blocks ahead |
| `kcolb depeg` | [`depeg-monitor`](https://github.com/kcolbchain/depeg-monitor) | multi-source stablecoin depeg assessment |

Each subcommand imports the real toolkit when it is on `PYTHONPATH`, and otherwise
falls back to a clearly-labelled, pure-stdlib **stub** that mirrors the toolkit's core
math — so `kcolb` always runs standalone. Every result carries a `source` field
(`"quoter"`/`"gas-oracle"`/`"depeg-monitor"`, or `"stub"`) so you can see which backend
served it.

## Quick start

```bash
pip install -e .

kcolb --help
kcolb quote --pair ETH/USDC --mid 2000 --spread-bps 50
kcolb gas   --chain arbitrum --blocks 10
kcolb depeg --symbol USDC --peg 1.0 --prices 0.999,1.0,1.001
```

Add `--json` to any subcommand for machine-readable output:

```bash
kcolb depeg --symbol USDC --peg 1.0 --prices 0.95,0.94,0.96 --json
# {
#   "symbol": "USDC", "severity": "critical", "deviation_bps": -500.0,
#   "consensus_price": 0.95, "sources_used": 3, "source": "stub", ...
# }
```

## Composing the real toolkits

The stubs let `kcolb` run with no dependencies. To delegate to the real toolkits,
put their importable roots on `PYTHONPATH` (they live alongside this repo in a
kcolbchain checkout):

```bash
# quoter (constant-spread strategy) and depeg-monitor (consensus layer)
PYTHONPATH="../quoter:../depeg-monitor/src" kcolb quote --pair ETH/USDC --mid 2000 --spread-bps 50
# -> "source": "quoter"
```

`gas-oracle` is a TypeScript toolkit with no Python binding, so `kcolb gas` always
serves its documented stub; the adapter keeps a `_load_gas_oracle` seam so a future
Python binding can be picked up without a CLI change.

## How the stub fallback works

```
kcolb <cmd>  ─►  adapter.run(...)
                     │
                     ├─ try: import real toolkit  ──►  real result  (source: "<toolkit>")
                     │
                     └─ except ImportError: ──────►  stub math      (source: "stub")
```

The stubs are intentionally faithful: for the same inputs they return the same
numbers as the toolkits they stand in for (verified in the test suite), so output
is stable whether or not a toolkit is installed.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | success |
| `1` | user/runtime error (bad input, validation failure) |
| `2` | no subcommand given (usage printed to stderr) |

## Project structure

```
src/kcolb_cli/
  cli.py            — argparse front-end, subcommand dispatch, --json
  adapters/
    quote.py        — quoter wrapper + stub
    gas.py          — gas-oracle stub (TS toolkit; seam for a future binding)
    depeg.py        — depeg-monitor wrapper + stub
tests/              — pytest: arg parsing, each subcommand happy path, stub fallback
```

## Running the tests

```bash
pytest -q
```

## License

MIT — see [LICENSE](LICENSE)
