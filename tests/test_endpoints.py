"""Exercise SDK request construction without sending SQL to a network."""

import json
import os
from unittest.mock import patch

import httpx
import pytest

from l0l1.core.config import Settings
from l0l1.models import ModelFactory


@pytest.fixture
def configure(monkeypatch):
    for name in list(os.environ):
        if name.startswith(("L0L1_", "OPENAI_", "ANTHROPIC_", "AZURE_")):
            monkeypatch.delenv(name)

    def load(**values):
        for name, value in values.items():
            monkeypatch.setenv(name, value)
        config = Settings(_env_file=None)
        monkeypatch.setattr("l0l1.models.factory.settings", config)
        monkeypatch.setattr("l0l1.core.config.settings", config)
        return ModelFactory.create_model()

    return load


@pytest.fixture
def calls(monkeypatch):
    requests = []

    async def send(client, request, **kwargs):
        requests.append(request)
        if request.url.path.endswith("/embeddings"):
            data = {"data": [{"embedding": [0.5], "index": 0}]}
        elif request.url.path.endswith("/messages"):
            data = {
                "content": [{"type": "text", "text": "ok"}],
                "usage": {"input_tokens": 1, "output_tokens": 1},
            }
        else:
            data = {
                "choices": [
                    {"message": {"role": "assistant", "content": "ok"}}
                ]
            }
        return httpx.Response(200, json=data, request=request)

    monkeypatch.setattr(httpx.AsyncClient, "send", send)
    return requests


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "root",
    [None, "http://127.0.0.1:11434/v1/", "https://gateway.example/team/v1"],
)
async def test_openai_destinations(configure, calls, root):
    options = {"L0L1_OPENAI_BASE_URL": root} if root else {}
    provider = configure(
        OPENAI_API_KEY="test",
        L0L1_COMPLETION_MODEL="sql",
        L0L1_EMBEDDING_MODEL="vectors",
        **options,
    )
    sql = "SELECT '東京 🚀' " + "é" * 1100
    await provider.explain_sql_query(sql, "example_schema")
    await provider.generate_embedding(sql)
    base = (root or "https://api.openai.com/v1").rstrip("/")
    assert [str(r.url) for r in calls] == [
        base + "/chat/completions",
        base + "/embeddings",
    ]
    chat, vectors = [json.loads(r.content) for r in calls]
    assert chat["model"] == "sql"
    prompt = chat["messages"][0]["content"]
    assert sql in prompt and "example_schema" in prompt
    assert vectors["input"] == sql
    assert vectors["model"] == "vectors"


@pytest.mark.asyncio
async def test_custom_anthropic_no_implicit_public_fallback(configure, calls):
    provider = configure(
        L0L1_AI_PROVIDER="anthropic",
        ANTHROPIC_API_KEY="test",
        L0L1_ANTHROPIC_BASE_URL="https://messages.example/service",
        OPENAI_API_KEY="unused",
    )
    await provider.complete_text("SELECT 1")
    with pytest.raises(ValueError, match="L0L1_OPENAI_BASE_URL"):
        await provider.generate_embedding("private")
    assert [str(r.url) for r in calls] == [
        "https://messages.example/service/v1/messages"
    ]


@pytest.mark.asyncio
async def test_explicit_embedding_endpoint(configure, calls):
    provider = configure(
        L0L1_AI_PROVIDER="anthropic",
        ANTHROPIC_API_KEY="test",
        L0L1_OPENAI_BASE_URL="https://vectors.example/v1",
        OPENAI_API_KEY="test",
        L0L1_EMBEDDING_MODEL="custom-vector",
    )
    await provider.generate_embedding("SELECT 1")
    assert str(calls[0].url) == "https://vectors.example/v1/embeddings"
    assert json.loads(calls[0].content)["model"] == "custom-vector"


AZURE = dict(
    L0L1_AI_PROVIDER="azure",
    AZURE_OPENAI_API_KEY="test",
    L0L1_AZURE_ENDPOINT="https://sql.example",
    L0L1_AZURE_API_VERSION="2024-10-21",
    L0L1_AZURE_DEPLOYMENT="chat",
)


@pytest.mark.asyncio
async def test_azure_deployments(configure, calls):
    provider = configure(**AZURE, L0L1_AZURE_EMBEDDING_DEPLOYMENT="vectors")
    await provider.complete_text("SELECT 1")
    await provider.generate_embedding("SELECT 1")
    assert [r.url.path for r in calls] == [
        "/openai/deployments/chat/chat/completions",
        "/openai/deployments/vectors/embeddings",
    ]
    for request in calls:
        assert request.url.host == "sql.example"
        assert request.url.params["api-version"] == "2024-10-21"


@pytest.mark.asyncio
async def test_missing_embedding_deployment(configure, calls):
    provider = configure(**AZURE)
    with pytest.raises(ValueError, match="EMBEDDING_DEPLOYMENT"):
        await provider.generate_embedding("SELECT 1")
    assert not calls


@pytest.mark.asyncio
async def test_bedrock_uses_sdk_chain(configure, calls):
    with patch("anthropic.AsyncAnthropicBedrock") as sdk:
        provider = configure(
            L0L1_AI_PROVIDER="bedrock",
            L0L1_COMPLETION_MODEL="profile-id",
            OPENAI_API_KEY="unused",
        )
        sdk.assert_called_once_with()
        assert provider.completion_model == "profile-id"
        with pytest.raises(ValueError, match="L0L1_OPENAI_BASE_URL"):
            await provider.generate_embedding("SELECT 1")
    assert not calls


@pytest.mark.parametrize("address", ["", "invalid", "https://host/v1?x=y"])
def test_bad_url_does_not_select_default(configure, calls, address):
    with pytest.raises(ValueError, match="L0L1_OPENAI_BASE_URL"):
        configure(OPENAI_API_KEY="test", L0L1_OPENAI_BASE_URL=address)
    assert not calls


@pytest.mark.asyncio
async def test_failed_chat_does_not_resubmit_elsewhere(configure, monkeypatch):
    from openai import BadRequestError

    urls = []

    async def reject(client, request, **kwargs):
        urls.append(str(request.url))
        return httpx.Response(
            400, json={"error": "unknown model"}, request=request
        )

    monkeypatch.setattr(httpx.AsyncClient, "send", reject)
    provider = configure(
        OPENAI_API_KEY="test",
        L0L1_OPENAI_BASE_URL="https://gateway.example/v1",
    )
    with pytest.raises(BadRequestError):
        await provider.complete_text("SELECT 1")
    assert urls == ["https://gateway.example/v1/chat/completions"]


@pytest.mark.asyncio
async def test_existing_anthropic_embedding_fallback(configure, calls):
    provider = configure(
        L0L1_AI_PROVIDER="anthropic",
        ANTHROPIC_API_KEY="test",
        OPENAI_API_KEY="test",
    )
    await provider.generate_embedding("SELECT 1")
    assert str(calls[0].url) == "https://api.openai.com/v1/embeddings"
