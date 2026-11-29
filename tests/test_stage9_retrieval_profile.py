"""Stage 9 isolated retrieval timing probe uses synthetic, read-only stubs."""
from __future__ import annotations

import asyncio
import base64
from types import SimpleNamespace
from uuid import uuid4

import pytest

from src.core.services.chat.chat_identity_service import ChatIdentity
from src.core.services.knowledge.knowledge_index_service import KnowledgeIndexService
from src.infrastructure.scripts.profile_stage9_retrieval import (
    ProfileError, check_environment, decode_question, profile_retrieval_async,
    scoped_reranking_budget, summarize, verify_corpus,
)


class Config:
    def get(self, key, default=None):
        if key == "retrieval.rerank_candidates":
            return 5
        return default


class Embedding:
    model_version = "SYNTHETIC"
    dimension = 1024

    async def embed_async(self, texts):
        return [[0.1] * 1024 for _ in texts]


class Vectors:
    def __init__(self, candidate):
        self.candidate = candidate
        self.calls = []

    async def query_async(self, audience, vector, using, filters, limit):
        self.calls.append((audience, using, filters, limit))
        return [self.candidate]


class Reranker:
    async def rerank_async(self, query, texts):
        return [(0, 3.0)]


class Repository:
    def __init__(self, candidate):
        payload = candidate["payload"]
        self.document = SimpleNamespace(
            version=1, embedding_model_version="SYNTHETIC",
            audience="public", chunk_ids=[candidate["id"]],
        )
        self.id = payload["document_id"]

    async def visible_async(self, document_ids, identity):
        assert document_ids == [self.id]
        assert identity.audience == "public"
        return {self.id: self.document}


def build_service():
    doc_id, chunk_id = str(uuid4()), str(uuid4())
    candidate = {"id": chunk_id, "payload": {
        "document_id": doc_id, "chunk_id": chunk_id, "version": 1,
        "title": "FA-BENCH-synthetic-01234567-hr-leave",
        "text": "درخواست مرخصی دو روز کاری پیش از شروع ثبت می‌شود",
        "location": {"section": "text"}, "audience": "public",
        "embedding_model_version": "SYNTHETIC", "active": True,
    }}
    embedding, vectors, reranker, repository = Embedding(), Vectors(candidate), Reranker(), Repository(candidate)
    service = KnowledgeIndexService(repository, None, None, embedding, reranker, vectors, Config())
    return service, vectors


def test_probe_environment_and_question_encoding():
    with pytest.raises(ProfileError):
        check_environment({"ENV_TYPE": "production", "CHATBOT_STAGE9_ISOLATED": "1"})
    with pytest.raises(ProfileError):
        check_environment({"ENV_TYPE": "development"})
    check_environment({"ENV_TYPE": "development", "CHATBOT_STAGE9_ISOLATED": "1"})
    question = "درخواست مرخصی چند روز قبل است؟"
    assert decode_question(base64.b64encode(question.encode("utf-8")).decode("ascii")) == question
    for invalid in ("!!", base64.b64encode(b"\xff").decode("ascii"), ""):
        with pytest.raises(ProfileError):
            decode_question(invalid)


def test_corpus_guard_rejects_external_or_unapproved_data():
    prefix = "FA-BENCH-synthetic-01234567-"
    valid = [
        SimpleNamespace(
            title=prefix + str(i), audience="public", tenant_id=None, status="approved",
        )
        for i in range(10)
    ]
    verify_corpus(valid, False, prefix)
    with pytest.raises(ProfileError):
        verify_corpus(valid, True, prefix)
    with pytest.raises(ProfileError):
        verify_corpus(valid[:9], False, prefix)
    changed = list(valid)
    changed[2] = SimpleNamespace(
        title="EXTERNAL", audience="internal", tenant_id="tenant", status="approved",
    )
    with pytest.raises(ProfileError):
        verify_corpus(changed, False, prefix)
    changed[2] = SimpleNamespace(
        title=prefix + "2", audience="public", tenant_id=None, status="registered",
    )
    with pytest.raises(ProfileError):
        verify_corpus(changed, False, prefix)


@pytest.mark.asyncio
async def test_real_service_pipeline_is_timed_without_writes_or_persistent_patching():
    service, vectors = build_service()
    original_embed = service._embedding.embed_async
    original_query = vectors.query_async
    identity = ChatIdentity("synthetic-development-public", "public")
    row = await profile_retrieval_async(
        service, identity, "مرخصی دو روز کاری",
        "FA-BENCH-synthetic-01234567-hr-leave",
    )
    assert row["returned_hits"] == 1
    assert row["top1_score"] == 3.0 and row["top1_expected"] is True
    assert row["expected_rank"] == 1
    assert row["expected_rank_score"] == 3.0
    assert row["score_gate_at_zero_accepted_hits"] == 1
    assert row["total_ms"] >= 0
    assert row["calls"]["embedding_ms"] == 1
    assert row["calls"]["qdrant_dense_ms"] == 1
    assert row["calls"]["qdrant_lexical_ms"] == 1
    assert row["calls"]["rrf_ms"] == 1
    assert row["calls"]["sql_visibility_ms"] == 1
    assert row["calls"]["reranking_ms"] == 1
    assert len(vectors.calls) == 2
    assert all(x[0] == "public" for x in vectors.calls)
    assert all("audience" in str(x[2]) for x in vectors.calls)
    assert service._embedding.embed_async == original_embed
    assert vectors.query_async == original_query
    result = summarize([row, row])
    assert result["total_ms"]["median"] == row["total_ms"]


@pytest.mark.asyncio
async def test_probe_restores_wrappers_on_retrieval_failure():
    service, vectors = build_service()

    async def failed(query, texts):
        raise RuntimeError("synthetic error")

    service._reranking.rerank_async = failed
    original_query = vectors.query_async
    with pytest.raises(RuntimeError, match="synthetic error"):
        await profile_retrieval_async(
            service, ChatIdentity("synthetic-development-public", "public"), "مرخصی",
        )
    assert vectors.query_async == original_query


def test_candidate_budget_is_cli_only_and_restored_after_failure():
    service, _ = build_service()
    assert (service._first_stage, service._rerank_candidates, service._final) == (20, 5, 5)
    with scoped_reranking_budget(service, 3):
        assert (service._first_stage, service._rerank_candidates, service._final) == (20, 3, 3)
    assert (service._first_stage, service._rerank_candidates, service._final) == (20, 5, 5)
    with pytest.raises(RuntimeError, match="forced exit"):
        with scoped_reranking_budget(service, 3):
            raise RuntimeError("forced exit")
    assert (service._rerank_candidates, service._final) == (5, 5)
    for invalid in (0, -1, 6, 99, True, "3"):
        with pytest.raises(ProfileError):
            with scoped_reranking_budget(service, invalid):
                pass
        assert (service._rerank_candidates, service._final) == (5, 5)


@pytest.mark.asyncio
async def test_candidate_budget_uses_existing_retrieval_path_and_restores_settings():
    service, _ = build_service()
    identity = ChatIdentity("synthetic-development-public", "public")
    with scoped_reranking_budget(service, 3):
        profiled = await profile_retrieval_async(
            service, identity, "مرخصی دو روز", "FA-BENCH-synthetic-01234567-hr-leave",
        )
        assert service._rerank_candidates == 3 and service._final == 3
        assert profiled["top1_expected"] is True
    assert service._rerank_candidates == 5 and service._final == 5


@pytest.mark.asyncio
async def test_profile_evidence_span_is_checked_without_exposing_source_text():
    service, _ = build_service()
    identity = ChatIdentity("synthetic-development-public", "public")
    title = "FA-BENCH-synthetic-01234567-hr-leave"
    good = await profile_retrieval_async(service, identity, "مرخصی", title, "دو روز کاری")
    bad = await profile_retrieval_async(service, identity, "مرخصی", title, "پاسخ ساختگی ناموجود")
    assert good["expected_answer_present"] is True
    assert bad["expected_answer_present"] is False
    assert "text" not in good and "reference_answer" not in good
