"""Read-only Stage 9 timing probe of the real, authorized Stage 5 retrieval path.

Run only within an explicitly marked isolated development Compose app. Neither
the service implementation nor its data, indexes or runtime configuration change.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import binascii
from collections import defaultdict
from contextlib import ExitStack, contextmanager
import json
import math
import os
import re
import statistics
import sys
from time import perf_counter_ns
from unittest.mock import patch

import src.core.services.knowledge.knowledge_index_service as knowledge_module
from src.core.services.chat.chat_identity_service import ChatIdentityService
from src.core.services.knowledge.knowledge_index_service import KnowledgeIndexService
from src.infrastructure.context.sql_db.psql_dbcontext import PsqlDbContext
from src.infrastructure.di.bootstrap import bootstrap_di
from src.infrastructure.di.inject import resolve


STAGES = (
    "embedding_ms", "sparse_encoding_ms", "qdrant_dense_ms",
    "qdrant_lexical_ms", "rrf_ms", "sql_visibility_ms", "reranking_ms",
)
RUN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{5,31}\Z")
CASE_ID = re.compile(r"[a-z][a-z0-9_-]{1,49}\Z")
SOURCE_KEY = re.compile(r"[a-z][a-z0-9-]{2,40}\Z")
HASH_PREFIX = re.compile(r"[0-9a-f]{8}\Z")


class ProfileError(RuntimeError):
    """Invalid isolated benchmark conditions; no credential details exposed."""


def check_environment(environment: dict[str, str]) -> None:
    if environment.get("ENV_TYPE", "").lower() != "development":
        raise ProfileError("Development mode is required")
    if environment.get("CHATBOT_STAGE9_ISOLATED") != "1":
        raise ProfileError("Explicit CHATBOT_STAGE9_ISOLATED=1 is required")


def decode_question(value: str) -> str:
    try:
        raw = base64.b64decode(value, validate=True)
        if len(raw) > 8192:
            raise ProfileError("Encoded question exceeds limit")
        question = raw.decode("utf-8")
    except (ValueError, UnicodeError, binascii.Error) as exc:
        raise ProfileError("Question must be valid base64-encoded UTF-8") from exc
    if not question.strip() or len(question) > 2048:
        raise ProfileError("Question must contain 1-2048 characters")
    return question


def verify_corpus(documents: list, has_more: bool, prefix: str) -> None:
    if has_more or len(documents) != 10:
        raise ProfileError("Expected exactly ten scoped synthetic documents")
    titles = [document.title for document in documents]
    if len(set(titles)) != 10 or any(
        not title.startswith(prefix)
        or document.audience != "public"
        or document.tenant_id is not None
        or document.status != "approved"
        for title, document in zip(titles, documents)
    ):
        raise ProfileError("Corpus is not the approved isolated public fixture")


@contextmanager
def scoped_reranking_budget(service: KnowledgeIndexService, requested: int | None):
    """Apply a smaller candidate/final budget only inside this isolated CLI call."""
    configured_candidates = service._rerank_candidates
    configured_final = service._final
    if requested is not None:
        if type(requested) is not int or not 1 <= requested <= configured_candidates:
            raise ProfileError("Candidate budget must be between 1 and the configured limit")
    try:
        if requested is not None:
            service._rerank_candidates = requested
            service._final = min(configured_final, requested)
        yield
    finally:
        service._rerank_candidates = configured_candidates
        service._final = configured_final


def _ms(nanoseconds: int) -> float:
    return round(nanoseconds / 1_000_000, 3)


async def profile_retrieval_async(
    service: KnowledgeIndexService, identity, question: str, expected_title: str | None = None,
    reference_answer: str | None = None,
) -> dict:
    """Time actual provider calls without modifying shared service code or persisted data."""
    elapsed: dict[str, int] = defaultdict(int)
    calls: dict[str, int] = defaultdict(int)

    def timed_sync(key: str, function):
        def wrapped(*args, **kwargs):
            start = perf_counter_ns()
            try:
                return function(*args, **kwargs)
            finally:
                elapsed[key] += perf_counter_ns() - start
                calls[key] += 1
        return wrapped

    def timed_async(key: str, function):
        async def wrapped(*args, **kwargs):
            start = perf_counter_ns()
            try:
                return await function(*args, **kwargs)
            finally:
                elapsed[key] += perf_counter_ns() - start
                calls[key] += 1
        return wrapped

    query_async = service._vectors.query_async

    async def timed_vector_query(audience, vector, using, filters, limit):
        key = {"dense": "qdrant_dense_ms", "lexical": "qdrant_lexical_ms"}.get(using)
        if key is None:
            raise ProfileError("Unexpected vector query type")
        return await timed_async(key, query_async)(audience, vector, using, filters, limit)

    with ExitStack() as patches:
        patches.enter_context(patch.object(
            service._embedding, "embed_async",
            timed_async("embedding_ms", service._embedding.embed_async),
        ))
        patches.enter_context(patch.object(
            service._vectors, "query_async", timed_vector_query,
        ))
        patches.enter_context(patch.object(
            service._documents, "visible_async",
            timed_async("sql_visibility_ms", service._documents.visible_async),
        ))
        patches.enter_context(patch.object(
            service._reranking, "rerank_async",
            timed_async("reranking_ms", service._reranking.rerank_async),
        ))
        patches.enter_context(patch.object(
            knowledge_module, "sparse_keywords",
            timed_sync("sparse_encoding_ms", knowledge_module.sparse_keywords),
        ))
        patches.enter_context(patch.object(
            knowledge_module, "reciprocal_rank_fusion",
            timed_sync("rrf_ms", knowledge_module.reciprocal_rank_fusion),
        ))
        start = perf_counter_ns()
        hits = await service.retrieve_async(identity, question)
        total_ns = perf_counter_ns() - start

    other_ns = max(0, total_ns - sum(elapsed.values()))
    top = hits[0] if hits else {}
    score = top.get("score")
    matching = [
        (rank, hit) for rank, hit in enumerate(hits, 1)
        if expected_title is not None and hit.get("title") == expected_title
    ]
    first_match = matching[0] if matching else None
    raw_expected_score = first_match[1].get("score") if first_match else None
    expected_score = (
        float(raw_expected_score)
        if type(raw_expected_score) in (int, float) and math.isfinite(raw_expected_score)
        else None
    )
    gated = sum(
        type(hit.get("score")) in (int, float)
        and math.isfinite(hit["score"]) and hit["score"] >= 0
        for hit in hits
    )
    return {
        "total_ms": _ms(total_ns),
        **{key: _ms(elapsed[key]) for key in STAGES},
        "other_ms": _ms(other_ns),
        "calls": {key: calls[key] for key in STAGES},
        "returned_hits": len(hits),
        "top1_score": float(score) if type(score) in (int, float) and math.isfinite(score) else None,
        "top1_expected": (
            top.get("title") == expected_title if expected_title is not None else None
        ),
        "expected_rank": first_match[0] if first_match else None,
        "expected_rank_score": expected_score,
        "expected_answer_present": (
            any(reference_answer in hit.get("text", "") for _, hit in matching)
            if reference_answer is not None else None
        ),
        # Diagnostic only: the actual gate remains inside RagService.
        "score_gate_at_zero_accepted_hits": gated,
    }


def summarize(samples: list[dict]) -> dict:
    if not samples:
        raise ProfileError("No measurements collected")
    metrics = ("total_ms", *STAGES, "other_ms")
    return {
        name: {
            "min": round(min(row[name] for row in samples), 3),
            "median": round(statistics.median(row[name] for row in samples), 3),
            "max": round(max(row[name] for row in samples), 3),
        }
        for name in metrics
    }


async def run_profile_async(
    args: argparse.Namespace, question: str, reference_answer: str | None = None,
) -> dict:
    check_environment(os.environ)
    bootstrap_di()
    db = resolve(PsqlDbContext)
    try:
        token = os.environ.get("CHATBOT_DEV_API_TOKEN", "")
        identity = resolve(ChatIdentityService).authenticate("Bearer " + token)
        if identity is None or identity.audience != "public" or identity.tenant_id is not None:
            raise ProfileError("Valid synthetic public development identity required")
        service = resolve(KnowledgeIndexService)
        prefix = f"FA-BENCH-{args.run_id}-{args.fixture_hash_prefix}-"
        documents, has_more = await service._documents.list_scoped_async(
            identity.subject, "public", 10, 0, tenant_id=None,
        )
        verify_corpus(documents, has_more, prefix)
        expected_title = prefix + args.expected_key if args.expected_key else None

        with scoped_reranking_budget(service, args.rerank_candidates):
            # Capture the effective configuration before the CLI-only override is restored.
            effective_config = {
                "first_stage": service._first_stage,
                "rerank_candidates": service._rerank_candidates,
                "final": service._final,
            }
            for _ in range(args.warmup):
                await profile_retrieval_async(
                    service, identity, question, expected_title, reference_answer,
                )
            samples = []
            for _ in range(args.runs):
                samples.append(await profile_retrieval_async(
                    service, identity, question, expected_title, reference_answer,
                ))
        return {
            "schema_version": 1,
            "benchmark": "stage9-retrieval-profile",
            "case_id": args.case_id,
            "audience": "public",
            "isolated_corpus_documents": len(documents),
            "run_id": args.run_id,
            "fixture_hash_prefix": args.fixture_hash_prefix,
            "expected_key": args.expected_key,
            "warmup": args.warmup,
            "runs": args.runs,
            "retrieval_configuration": effective_config,
            "cli_candidate_override": args.rerank_candidates,
            "samples": samples,
            "summary_ms": summarize(samples),
        }
    finally:
        await db.dispose_async()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case-id", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--fixture-hash-prefix", required=True)
    parser.add_argument("--question-b64", required=True)
    parser.add_argument("--expected-key", default=None)
    parser.add_argument("--reference-answer-b64", default=None,
                        help="Optional synthetic exact answer span; never echoed")
    parser.add_argument("--runs", type=int, default=2)
    parser.add_argument("--warmup", type=int, default=0)
    parser.add_argument("--rerank-candidates", type=int, default=None,
                        help="Isolated CLI-only budget from 1 up to the configured limit")
    args = parser.parse_args(argv)
    try:
        check_environment(os.environ)
        if not CASE_ID.fullmatch(args.case_id):
            raise ProfileError("Invalid case identifier")
        if not RUN_ID.fullmatch(args.run_id) or not HASH_PREFIX.fullmatch(args.fixture_hash_prefix):
            raise ProfileError("Invalid synthetic fixture identifier")
        if args.expected_key is not None and not SOURCE_KEY.fullmatch(args.expected_key):
            raise ProfileError("Invalid expected document key")
        if not 1 <= args.runs <= 5 or not 0 <= args.warmup <= 2:
            raise ProfileError("Runs must be 1-5 and warmup must be 0-2")
        if args.rerank_candidates is not None and not 1 <= args.rerank_candidates <= 100:
            raise ProfileError("Candidate budget must be between 1 and 100")
        question = decode_question(args.question_b64)
        if args.reference_answer_b64 is not None and args.expected_key is None:
            raise ProfileError("Reference answer requires a source key")
        reference_answer = (
            decode_question(args.reference_answer_b64)
            if args.reference_answer_b64 is not None else None
        )
        result = asyncio.run(run_profile_async(args, question, reference_answer))
        print(json.dumps(result, ensure_ascii=True, separators=(",", ":")), flush=True)
        return 0
    except Exception as exc:
        # Do not print queries, connection strings, URLs or upstream error bodies.
        print(f"Retrieval profile failed ({type(exc).__name__})", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
