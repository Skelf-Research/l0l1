"""Tests for CLI/config defaults that affect exposure of secrets and the server."""

import importlib
import inspect

from typer.testing import CliRunner

from l0l1.core.config import Settings, redact_url

cli_main = importlib.import_module("l0l1.cli.main")


def test_redact_url_hides_password():
    assert redact_url("postgresql://user:s3cret@db:5432/l0l1") == "postgresql://user:***@db:5432/l0l1"
    assert redact_url("postgresql://user:p@ss@db/x") == "postgresql://user:***@db/x"
    assert redact_url("postgresql://user@db/x") == "postgresql://user@db/x"
    assert redact_url("sqlite:///./l0l1.db") == "sqlite:///./l0l1.db"


def test_config_show_does_not_print_database_password(monkeypatch):
    monkeypatch.setattr(cli_main.settings, "database_url", "postgresql://user:s3cret@db/x")
    result = CliRunner().invoke(cli_main.app, ["config-show"], env={"COLUMNS": "200"})
    assert result.exit_code == 0, result.output
    assert "s3cret" not in result.output
    assert "user:***@db/x" in result.output


def test_server_binds_to_localhost_by_default(monkeypatch):
    monkeypatch.delenv("L0L1_API_HOST", raising=False)
    assert Settings(_env_file=None).api_host == "127.0.0.1"
    host_option = inspect.signature(cli_main.serve).parameters["host"].default
    assert host_option.default == "127.0.0.1"
