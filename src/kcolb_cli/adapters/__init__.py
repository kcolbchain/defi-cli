"""Toolkit adapters for the ``kcolb`` CLI.

Each module here exposes a single ``run(...) -> dict`` entry point. ``run``
first tries to import the real sibling toolkit (``quoter``, ``gas-oracle``,
``depeg-monitor``); if that import fails — because the toolkit is not on
``PYTHONPATH`` — it transparently falls back to a pure-stdlib stub that
mirrors the toolkit's core math. Every payload carries a ``"source"`` key
(``"<toolkit>"`` or ``"stub"``) so callers can see which backend served it.
"""
