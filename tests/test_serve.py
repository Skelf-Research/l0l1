from unittest.mock import Mock

import pytest
import uvicorn
from typer.testing import CliRunner

from l0l1.cli.main import app, settings


@pytest.mark.parametrize(
    "options, host, port",
    [
        ([], "localhost", 9123),
        (["--port", "9000"], "localhost", 9000),
        (["--host", "127.0.0.1"], "127.0.0.1", 9123),
        (["--port", "0"], "localhost", 0),
    ],
)
def test_serve_uses_settings_for_omitted_options(monkeypatch, options, host, port):
    monkeypatch.setattr(settings, "api_host", "localhost")
    monkeypatch.setattr(settings, "api_port", 9123)
    run = Mock()
    monkeypatch.setattr(uvicorn, "run", run)

    result = CliRunner().invoke(app, ["serve", *options])

    assert result.exit_code == 0, result.output
    run.assert_called_once_with("l0l1.api.main:app", host=host, port=port, reload=False)
