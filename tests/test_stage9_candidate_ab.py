"""Synthetic tests for read-only Stage 9 full-corpus candidate evaluation."""
from __future__ import annotations

from hashlib import sha256
import json
from types import SimpleNamespace

import pytest

from src.infrastructure.scripts.benchmark_stage9_candidate_ab import (
    BenchmarkError, aggregate, execute_profile, load_benchmark_inputs,
    run_benchmark,
)


def fixture_data(tmp_path):
    cases = [
        {"id": f"synthetic-{i+1}", "question": f"question {i+1}",
         "source_key": f"doc-{i//2}", "reference_answer": "answer"}
        for i in range(20)
    ]
    fixture = {"schema_version": 1, "documents": [{"key": f"doc-{i}"} for i in range(10)]}
    dataset = {"schema_version": 1, "source_fixture": "stage5_fa_fixture.json",
               "cases": cases, "negative_controls": ["negative one", "negative two"]}
    fp = tmp_path / "fixture.json"
    fp.write_text(json.dumps(fixture), encoding="utf-8")
    rp = tmp_path / "report.json"
    rp.write_text(json.dumps({"mode": "full", "shared_corpus_warning": False,
                             "run_id": "synthetic01", "fixture_sha256": sha256(fp.read_bytes()).hexdigest()}),
                  encoding="utf-8")
    dp = tmp_path / "dataset.json"
    dp.write_text(json.dumps(dataset), encoding="utf-8")
    return dp, rp, fp


def fake_runner(command, **kwargs):
    def arg(name):
        return command[command.index(name) + 1]
    assert command[:4] == ["docker", "compose", "--project-name", "stage5-fa-benchmark"]
    assert "CHATBOT_STAGE9_ISOLATED=1" in command
    budget = int(arg("--rerank-candidates"))
    case_id = arg("--case-id")
    positive = "--expected-key" in command
    row = {"total_ms": budget * 1000.0, "reranking_ms": budget * 900.0,
           "embedding_ms": 100.0, "returned_hits": budget,
           "expected_rank": 1 if positive else None,
           "expected_rank_score": 4.1 if positive else None,
           "expected_answer_present": True if positive else None,
           "top1_score": 4.1 if positive else -2.0,
           "top1_expected": True if positive else None,
           "score_gate_at_zero_accepted_hits": budget if positive else 0}
    result = {"case_id": case_id, "run_id": arg("--run-id"),
              "fixture_hash_prefix": arg("--fixture-hash-prefix"),
              "isolated_corpus_documents": 10, "audience": "public",
              "cli_candidate_override": budget,
              "retrieval_configuration": {"rerank_candidates": budget, "final": budget},
              "samples": [row]}
    return SimpleNamespace(returncode=0, stdout=json.dumps(result), stderr="")


def test_stage9_inputs_have_hard_limits_and_verified_fixture_hash(tmp_path):
    dataset, report, fixture = fixture_data(tmp_path)
    cases, meta = load_benchmark_inputs(dataset, report, fixture)
    assert len(cases) == 22
    assert cases[0]["source_key"] == "doc-0"
    assert cases[-1]["source_key"] is None
    assert meta["run_id"] == "synthetic01"
    changed = json.loads(report.read_text(encoding="utf-8"))
    changed["shared_corpus_warning"] = True
    report.write_text(json.dumps(changed), encoding="utf-8")
    with pytest.raises(BenchmarkError, match="mismatch"):
        load_benchmark_inputs(dataset, report, fixture)


def test_complete_synthetic_budget_ab_and_grounding_gate(tmp_path):
    cases, meta = load_benchmark_inputs(*fixture_data(tmp_path))
    report = run_benchmark(cases, meta, timeout_seconds=60, runner=fake_runner)
    assert len(report["results"]) == 44
    assert report["summary"]["budgets"]["3"]["top1_accuracy"] == 1.0
    assert report["summary"]["budgets"]["5"]["recall_at_budget"] == 1.0
    assert report["summary"]["budgets"]["3"]["negative_score_gate_pass"] == 2
    assert report["summary"]["candidate_3_quality_accepted"] is True
    assert report["results"][0]["budget"] == 5
    assert report["results"][2]["budget"] == 3
    assert report["summary"]["budgets"]["3"]["median_retrieval_ms"] == 3000.0


def test_budget_regressions_are_exposed_not_silently_accepted(tmp_path):
    cases, meta = load_benchmark_inputs(*fixture_data(tmp_path))
    report = run_benchmark(cases, meta, timeout_seconds=60, runner=fake_runner)
    records = report["results"]
    proposed = next(r for r in records if r["id"] == cases[0]["id"] and r["budget"] == 3)
    proposed["expected_rank"] = None
    proposed["expected_answer_present"] = False
    proposed["expected_rank_score"] = None
    result = aggregate(records)
    assert result["candidate_3_quality_accepted"] is False
    assert result["regressed_case_ids"] == [cases[0]["id"]]
    negative = next(r for r in records if r["id"] == "negative_2" and r["budget"] == 3)
    negative["score_gate_at_zero_accepted_hits"] = 1
    assert "negative_2" in aggregate(records)["regressed_case_ids"]


def test_upstream_failure_is_sanitized_and_mismatched_result_rejected():
    case = {"id": "case-one", "source_key": "doc-0",
            "question": "synthetic", "reference_answer": "answer"}
    meta = {"run_id": "synthetic01", "fixture_hash_prefix": "01234567"}
    def failed(*_args, **_kwargs):
        return SimpleNamespace(returncode=1, stdout="", stderr="secret upstream token")
    with pytest.raises(BenchmarkError) as e:
        execute_profile(case, 3, meta, 60, runner=failed)
    assert "secret" not in str(e.value)
    def mismatched(command, **kwargs):
        response = fake_runner(command, **kwargs)
        payload = json.loads(response.stdout)
        payload["cli_candidate_override"] = 5
        return SimpleNamespace(returncode=0, stdout=json.dumps(payload), stderr="")
    with pytest.raises(BenchmarkError, match="mismatched"):
        execute_profile(case, 3, meta, 60, runner=mismatched)
