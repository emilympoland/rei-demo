"""Regression tests for the silent retrieval 401 that produced fabricated answers."""

from __future__ import annotations

import pytest

from concierge import tools
from concierge.retrieval import _resolve_embeddings_api_key


def test_resolve_embeddings_api_key_prefers_dedicated_key(monkeypatch):
    monkeypatch.setenv("OPENAI_EMBEDDINGS_API_KEY", "sk-embeddings")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-chat")
    assert _resolve_embeddings_api_key() == "sk-embeddings"


def test_resolve_embeddings_api_key_falls_back_to_openai_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_EMBEDDINGS_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-chat")
    assert _resolve_embeddings_api_key() == "sk-chat"


def test_resolve_embeddings_api_key_rejects_langsmith_key(monkeypatch):
    monkeypatch.delenv("OPENAI_EMBEDDINGS_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "lsv2_sk_deadbeef")
    with pytest.raises(RuntimeError, match="OPENAI_EMBEDDINGS_API_KEY"):
        _resolve_embeddings_api_key()


def test_resolve_embeddings_api_key_requires_a_key(monkeypatch):
    monkeypatch.delenv("OPENAI_EMBEDDINGS_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="OPENAI_EMBEDDINGS_API_KEY"):
        _resolve_embeddings_api_key()


def test_search_rei_docs_returns_sentinel_when_retrieval_fails(monkeypatch):
    def boom(query, k=4):
        raise RuntimeError("401 Incorrect API key provided: lsv2_sk_...")

    monkeypatch.setattr(tools, "retrieve", boom)
    result = tools.search_rei_docs.invoke({"query": "return window"})
    assert result.startswith("RETRIEVAL_UNAVAILABLE:")
    assert "Do not answer from memory" in result
