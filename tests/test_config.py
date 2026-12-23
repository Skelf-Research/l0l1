"""Tests for list-valued settings read from the environment."""

import pytest

from l0l1.core.config import Settings

ORIGINS = ["http://localhost:3000", "http://localhost:8000"]


@pytest.mark.parametrize(
    "raw",
    [
        "http://localhost:3000,http://localhost:8000",
        "http://localhost:3000, http://localhost:8000",
        '["http://localhost:3000", "http://localhost:8000"]',
    ],
)
def test_cors_origins_comma_and_json(monkeypatch, raw):
    monkeypatch.setenv("L0L1_CORS_ORIGINS", raw)
    assert Settings(_env_file=None).cors_origins == ORIGINS


def test_cors_origins_single_value(monkeypatch):
    monkeypatch.setenv("L0L1_CORS_ORIGINS", "http://localhost:3000")
    assert Settings(_env_file=None).cors_origins == ["http://localhost:3000"]


@pytest.mark.parametrize("raw", ["PERSON,EMAIL_ADDRESS", '["PERSON", "EMAIL_ADDRESS"]'])
def test_pii_entities_comma_and_json(monkeypatch, raw):
    monkeypatch.setenv("L0L1_PII_ENTITIES", raw)
    assert Settings(_env_file=None).pii_entities == ["PERSON", "EMAIL_ADDRESS"]


def test_defaults_without_env(monkeypatch):
    monkeypatch.delenv("L0L1_CORS_ORIGINS", raising=False)
    monkeypatch.delenv("L0L1_PII_ENTITIES", raising=False)
    settings = Settings(_env_file=None)
    assert settings.cors_origins == ORIGINS
    assert "PERSON" in settings.pii_entities


def test_env_example_loads(tmp_path, monkeypatch):
    """Copying .env.example to .env must not break startup (#9)."""
    import pathlib

    example = pathlib.Path(__file__).resolve().parent.parent / ".env.example"
    monkeypatch.delenv("L0L1_CORS_ORIGINS", raising=False)
    monkeypatch.delenv("L0L1_PII_ENTITIES", raising=False)
    settings = Settings(_env_file=str(example))
    assert settings.cors_origins == ORIGINS
