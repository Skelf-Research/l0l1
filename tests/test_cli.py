from typer.testing import CliRunner

from l0l1.cli.main import app
from l0l1.services.pattern_store import PatternStore


def test_learning_stats_runs_without_api_key_or_existing_database(
    monkeypatch, tmp_path
):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(PatternStore, "_instance", None)

    result = CliRunner().invoke(app, ["learning-stats", "--workspace", "test"])

    assert result.exit_code == 0
    assert "Learning Statistics - Workspace: test" in result.output
    assert "Total Learned Queries" in result.output
    assert "0" in result.output
    assert (tmp_path / "data" / "learning_patterns.db").is_file()
