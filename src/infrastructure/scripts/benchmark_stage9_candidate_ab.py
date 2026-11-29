"""Read-only Stage 9 candidate-budget comparison on the isolated Persian corpus.

Invokes the existing guarded in-container retrieval profiler; never changes
FastAPI settings, source documents, indexes, or other projects' Compose stacks.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATASET = ROOT / "benchmarks" / "stage9_rag_qa_fa.json"
DEFAULT_STAGE5_REPORT = ROOT / "benchmarks" / "results" / "fa20261114125025-full.json"
DEFAULT_FIXTURE = ROOT / "benchmarks" / "stage5_fa_fixture.json"
ISOLATED_PROJECT = "stage5-fa-benchmark"
ID_PATTERN = re.compile(r"[a-z][a-z0-9_-]{1,49}\Z")
KEY_PATTERN = re.compile(r"[a-z][a-z0-9-]{2,40}\Z")
RUN_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{5,31}\Z")
HASH_PATTERN = re.compile(r"[a-f0-9]{64}\Z")


class BenchmarkError(RuntimeError):
    """Fail safely without logging prompts, tokens, or provider error bodies."""


def _read_json(path: Path) -> tuple[dict, bytes]:
    try:
        raw = path.read_bytes()
        parsed = json.loads(raw.decode("utf-8-sig"))
    except (OSError, ValueError, UnicodeError) as exc:
        raise BenchmarkError("Unable to read benchmark input JSON") from exc
    if not isinstance(parsed, dict):
        raise BenchmarkError("Benchmark input must be a JSON object")
    return parsed, raw


def load_benchmark_inputs(
    dataset_path: Path, report_path: Path, fixture_path: Path,
) -> tuple[list[dict], dict]:
    dataset, dataset_raw = _read_json(dataset_path)
    report, _ = _read_json(report_path)
    fixture, fixture_raw = _read_json(fixture_path)
    if (dataset.get("schema_version") != 1
            or dataset.get("source_fixture") != "stage5_fa_fixture.json"
            or not isinstance(dataset.get("cases"), list)
            or len(dataset["cases"]) != 20
            or not isinstance(dataset.get("negative_controls"), list)
            or len(dataset["negative_controls"]) != 2):
        raise BenchmarkError("Unexpected Stage 9 dataset format or case count")
    if (fixture.get("schema_version") != 1
            or not isinstance(fixture.get("documents"), list)
            or len(fixture["documents"]) != 10):
        raise BenchmarkError("Unexpected Stage 5 fixture")
    keys = {doc.get("key") for doc in fixture["documents"] if isinstance(doc, dict)}
    if len(keys) != 10 or not all(isinstance(k, str) and KEY_PATTERN.fullmatch(k) for k in keys):
        raise BenchmarkError("Invalid Stage 5 fixture keys")
    run_id, digest = report.get("run_id"), report.get("fixture_sha256")
    if (report.get("mode") != "full" or report.get("shared_corpus_warning") is not False
            or not isinstance(run_id, str) or not RUN_PATTERN.fullmatch(run_id)
            or not isinstance(digest, str) or not HASH_PATTERN.fullmatch(digest)
            or sha256(fixture_raw).hexdigest() != digest):
        raise BenchmarkError("Stage 5 isolated fixture/report mismatch")
    cases, seen = [], set()
    for entry in dataset["cases"]:
        if not isinstance(entry, dict):
            raise BenchmarkError("Invalid positive benchmark case")
        case_id, key = entry.get("id"), entry.get("source_key")
        question, answer = entry.get("question"), entry.get("reference_answer")
        if (not isinstance(case_id, str) or not ID_PATTERN.fullmatch(case_id)
                or case_id in seen or not isinstance(key, str) or key not in keys
                or not isinstance(question, str) or not 0 < len(question.strip()) <= 2048
                or not isinstance(answer, str) or not 0 < len(answer.strip()) <= 2048):
            raise BenchmarkError("Invalid positive benchmark case")
        seen.add(case_id)
        cases.append({"id": case_id, "source_key": key, "question": question,
                      "reference_answer": answer})
    for index, question in enumerate(dataset["negative_controls"], start=1):
        if not isinstance(question, str) or not 0 < len(question.strip()) <= 2048:
            raise BenchmarkError("Invalid negative benchmark question")
        cases.append({"id": f"negative_{index}", "source_key": None,
                      "question": question, "reference_answer": None})
    return cases, {"run_id": run_id, "fixture_hash_prefix": digest[:8],
                   "dataset_sha256": sha256(dataset_raw).hexdigest()}


def _b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def execute_profile(
    case: dict, budget: int, meta: dict, timeout_seconds: int,
    runner=subprocess.run,
) -> dict:
    command = [
        "docker", "compose", "--project-name", ISOLATED_PROJECT,
        "exec", "-T", "-e", "CHATBOT_STAGE9_ISOLATED=1", "app", "python", "-m",
        "src.infrastructure.scripts.profile_stage9_retrieval",
        "--case-id", case["id"], "--run-id", meta["run_id"],
        "--fixture-hash-prefix", meta["fixture_hash_prefix"],
        "--question-b64", _b64(case["question"]),
        "--rerank-candidates", str(budget), "--runs", "1",
    ]
    if case["source_key"] is not None:
        command.extend(("--expected-key", case["source_key"],
                        "--reference-answer-b64", _b64(case["reference_answer"])))
    try:
        completed = runner(command, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout_seconds,
                           check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise BenchmarkError("Isolated Docker profiler could not complete") from exc
    if completed.returncode != 0:
        raise BenchmarkError("Isolated Docker profiler failed (inspect local container logs)")
    try:
        result = json.loads(completed.stdout.strip())
    except (ValueError, AttributeError) as exc:
        raise BenchmarkError("Profiler returned invalid JSON") from exc
    if (not isinstance(result, dict) or result.get("case_id") != case["id"]
            or result.get("run_id") != meta["run_id"]
            or result.get("fixture_hash_prefix") != meta["fixture_hash_prefix"]
            or result.get("isolated_corpus_documents") != 10
            or result.get("audience") != "public"
            or result.get("cli_candidate_override") != budget
            or not isinstance(result.get("retrieval_configuration"), dict)
            or result["retrieval_configuration"].get("rerank_candidates") != budget
            or result["retrieval_configuration"].get("final") != budget
            or not isinstance(result.get("samples"), list)
            or len(result["samples"]) != 1):
        raise BenchmarkError("Profiler returned a mismatched isolated result")
    sample = result["samples"][0]
    if not isinstance(sample, dict):
        raise BenchmarkError("Profiler returned invalid sample")
    expected_rank = sample.get("expected_rank")
    if (type(sample.get("returned_hits")) is not int
            or not 0 <= sample["returned_hits"] <= budget
            or expected_rank is not None and (type(expected_rank) is not int
                                              or not 1 <= expected_rank <= budget)):
        raise BenchmarkError("Profiler returned invalid ranking data")
    for name in ("total_ms", "reranking_ms", "embedding_ms"):
        value = sample.get(name)
        if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
            raise BenchmarkError("Profiler returned invalid latency")
    accepted = sample.get("score_gate_at_zero_accepted_hits")
    if type(accepted) is not int or not 0 <= accepted <= sample["returned_hits"]:
        raise BenchmarkError("Profiler returned invalid score-gate data")
    if case["source_key"] is not None:
        if (sample.get("expected_answer_present") not in (True, False)
                or sample.get("expected_rank_score") is not None
                and type(sample["expected_rank_score"]) not in (float, int)):
            raise BenchmarkError("Profiler returned invalid evidence coverage data")
    return {
        "id": case["id"], "source_key": case["source_key"], "budget": budget,
        "expected_rank": expected_rank,
        "top1_expected": sample.get("top1_expected"),
        "expected_answer_present": sample.get("expected_answer_present"),
        "expected_rank_score": sample.get("expected_rank_score"),
        "top1_score": sample.get("top1_score"),
        "score_gate_at_zero_accepted_hits": accepted,
        "returned_hits": sample["returned_hits"],
        "total_ms": sample["total_ms"],
        "reranking_ms": sample["reranking_ms"],
        "embedding_ms": sample["embedding_ms"],
    }


def aggregate(records: list[dict]) -> dict:
    if len(records) != 44:
        raise BenchmarkError("Expected exactly 44 measurements")
    by_id = {}
    for record in records:
        case_id, budget = record["id"], record["budget"]
        if budget not in (3, 5) or budget in by_id.setdefault(case_id, {}):
            raise BenchmarkError("Duplicate or invalid candidate measurement")
        by_id[case_id][budget] = record
    if len(by_id) != 22 or any(set(group) != {3, 5} for group in by_id.values()):
        raise BenchmarkError("Incomplete case/budget pairs")
    summary = {}
    for budget in (5, 3):
        current = [row[budget] for row in by_id.values()]
        positives = [row for row in current if row["source_key"] is not None]
        negatives = [row for row in current if row["source_key"] is None]
        latencies = sorted(row["total_ms"] for row in current)
        if len(positives) != 20 or len(negatives) != 2:
            raise BenchmarkError("Invalid positive/negative case balance")
        summary[str(budget)] = {
            "positive_cases": len(positives), "negative_controls": len(negatives),
            "recall_at_budget": round(sum(x["expected_rank"] is not None for x in positives) / 20, 4),
            "mrr_at_budget": round(sum(1 / x["expected_rank"] if x["expected_rank"] else 0
                                        for x in positives) / 20, 4),
            "top1_accuracy": round(sum(x["expected_rank"] == 1 for x in positives) / 20, 4),
            "reference_span_covered": sum(x["expected_answer_present"] is True for x in positives),
            "positive_expected_score_gate_pass": sum(x["expected_rank_score"] is not None
                                                   and x["expected_rank_score"] >= 0 for x in positives),
            "negative_score_gate_pass": sum(x["score_gate_at_zero_accepted_hits"] == 0 for x in negatives),
            "median_retrieval_ms": round(statistics.median(latencies), 3),
            "p95_retrieval_ms": round(latencies[math.ceil(.95 * len(latencies)) - 1], 3),
            "median_reranking_ms": round(statistics.median(x["reranking_ms"] for x in current), 3),
        }
    regressions = []
    for case_id, pair in by_id.items():
        baseline, proposed = pair[5], pair[3]
        if baseline["source_key"] is not None:
            if (baseline["expected_rank"] is not None and proposed["expected_rank"] is None
                    or baseline["expected_rank"] == 1 and proposed["expected_rank"] != 1
                    or baseline["expected_answer_present"] and not proposed["expected_answer_present"]
                    or baseline["expected_rank_score"] is not None
                       and baseline["expected_rank_score"] >= 0
                       and (proposed["expected_rank_score"] is None
                            or proposed["expected_rank_score"] < 0)):
                regressions.append(case_id)
        elif (baseline["score_gate_at_zero_accepted_hits"] == 0
              and proposed["score_gate_at_zero_accepted_hits"] != 0):
            regressions.append(case_id)
    return {"budgets": summary, "regressed_case_ids": regressions,
            "candidate_3_quality_accepted": not regressions and (
                summary["3"]["recall_at_budget"] == 1.0
                and summary["3"]["reference_span_covered"] == 20
                and summary["3"]["positive_expected_score_gate_pass"] == 20
                and summary["3"]["negative_score_gate_pass"] == 2
            )}


def run_benchmark(cases: list[dict], meta: dict, timeout_seconds: int,
                  runner=subprocess.run) -> dict:
    records = []
    for index, case in enumerate(cases):
        for budget in ((5, 3) if index % 2 == 0 else (3, 5)):
            row = execute_profile(case, budget, meta, timeout_seconds, runner=runner)
            records.append(row)
            print(f"Measured {len(records)}/44: {case['id']} candidates={budget}", flush=True)
    return {"schema_version": 1, "benchmark": "stage9-rerank-budget-ab",
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "dataset_sha256": meta["dataset_sha256"],
            "run_id": meta["run_id"], "fixture_hash_prefix": meta["fixture_hash_prefix"],
            "budget_order": "alternating 5/3 and 3/5", "raw_score_gate_threshold": 0,
            "results": records, "summary": aggregate(records)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--stage5-report", type=Path, default=DEFAULT_STAGE5_REPORT)
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--timeout-seconds", type=int, default=480)
    args = parser.parse_args(argv)
    try:
        if not 60 <= args.timeout_seconds <= 900:
            raise BenchmarkError("Timeout must be between 60 and 900 seconds")
        if args.output.exists() or not args.output.parent.is_dir():
            raise BenchmarkError("Report destination missing or already exists")
        cases, meta = load_benchmark_inputs(args.dataset, args.stage5_report, args.fixture)
        report = run_benchmark(cases, meta, args.timeout_seconds)
        with args.output.open("x", encoding="utf-8") as output:
            json.dump(report, output, ensure_ascii=False, indent=2)
            output.write("\n")
        print(json.dumps(report["summary"], ensure_ascii=False, indent=2), flush=True)
        print(f"Report: {args.output}", flush=True)
        return 0
    except (BenchmarkError, OSError, ValueError) as exc:
        print(f"Stage 9 benchmark failed: {type(exc).__name__}", file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
