"""kcolb — a convenience CLI that composes the kcolbchain DeFi toolkits.

The CLI is intentionally zero-framework (Python stdlib + argparse only). Each
subcommand wraps a sibling toolkit when it is importable on ``PYTHONPATH`` and
otherwise serves a clearly-labelled, self-contained stub so ``kcolb`` always
runs standalone. See :mod:`kcolb_cli.cli` for the entry point.
"""

__version__ = "0.1.0"
