"""Tests for the ``kcolb`` argparse front-end: parsing, dispatch, --json."""

import json

import pytest

from kcolb_cli import cli


def test_build_parser_exposes_subcommands():
    parser = cli.build_parser()
    # argparse stores subcommand names on the subparsers action choices.
    subactions = [
        a for a in parser._actions if getattr(a, "choices", None) and "quote" in a.choices
    ]
    assert subactions, "no subparsers action found"
    choices = subactions[0].choices
    assert {"quote", "gas", "depeg"} <= set(choices)


def test_no_subcommand_prints_help_and_exits_nonzero(capsys):
    rc = cli.main([])
    assert rc == 2
    captured = capsys.readouterr()
    assert "usage" in (captured.out + captured.err).lower()


def test_help_flag_exits_zero(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--help"])
    assert exc.value.code == 0
    out = capsys.readouterr().out
    assert "quote" in out and "gas" in out and "depeg" in out


def test_quote_text_output(capsys):
    rc = cli.main(["quote", "--pair", "ETH/USDC", "--mid", "2000", "--spread-bps", "50"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "ETH/USDC" in out
    assert "bid" in out.lower() and "ask" in out.lower()


def test_quote_json_output_is_valid_json(capsys):
    rc = cli.main(["quote", "--pair", "ETH/USDC", "--mid", "2000", "--spread-bps", "50", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["pair"] == "ETH/USDC"
    assert payload["bid"] < payload["mid"] < payload["ask"]
    assert payload["source"] in ("quoter", "stub")


def test_gas_json_output(capsys):
    rc = cli.main(["gas", "--chain", "arbitrum", "--blocks", "10", "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["chain"] == "arbitrum"
    assert payload["blocks_ahead"] == 10
    assert payload["source"] in ("gas-oracle", "stub")


def test_gas_unknown_chain_is_user_error(capsys):
    rc = cli.main(["gas", "--chain", "nope", "--blocks", "10"])
    assert rc == 1
    err = capsys.readouterr().err
    assert "nope" in err or "chain" in err.lower()


def test_depeg_json_output(capsys):
    rc = cli.main(
        ["depeg", "--symbol", "USDC", "--peg", "1.0", "--prices", "0.95,0.94,0.96", "--json"]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["symbol"] == "USDC"
    assert payload["severity"] == "critical"
    assert payload["source"] in ("depeg-monitor", "stub")


def test_depeg_text_output(capsys):
    rc = cli.main(["depeg", "--symbol", "DAI", "--peg", "1.0", "--prices", "1.0,1.0,1.0"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "DAI" in out
    assert "normal" in out.lower()


def test_depeg_bad_prices_is_user_error(capsys):
    rc = cli.main(["depeg", "--symbol", "USDC", "--peg", "1.0", "--prices", "abc"])
    assert rc == 1
    assert "price" in capsys.readouterr().err.lower()
