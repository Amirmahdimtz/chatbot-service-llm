# Stage 9 — Software acceptance and deployment readiness (2026-11-29)

**Stage 9 software acceptance: COMPLETED** — the 2026-11-29 Windows run on
`e5ac86d83b5a5133d0dcd42e5705e2eb74db0790` and the matching
GitHub Actions run `46264076711` passed the agreed software delivery gates.
**Production model quality and deployment SLA: NOT ACCEPTED / OUT OF THIS GATE.**

## Acceptance decision and scope

**Software acceptance and model/deployment readiness are separate decisions.** Stage 9 delivers
the backend implementation, repeatable synthetic seed, scenario/API/E2E/security checks,
RAG retrieval and citation metadata tests, real PostgreSQL/Qdrant CI, measurement tools,
and Windows delivery instructions. The default local model and CPU are **development
baselines, not production quality/SLA guarantees**.

The user's 2026-11-29 decision is to complete Stage 9 software validation without
requiring a second local GGUF download, a new GPU server or claiming the known
Qwen3-1.7B numerical responses are accurate. This does **not** waive authorization,
data isolation, stream/persistence correctness, or truthful benchmark reporting.
A deployment is not certified by this document; organizational identity/integration
contracts and model/server performance must be revalidated before Production use.

## Stage 9 verifiable acceptance matrix

| Gate | Automated or observed evidence | Acceptance standard |
|---|---|---|
| Build and regression | CI Python 3.11 and 3.12: full pytest, compileall, Alembic history | Both green on final commit |
| Infrastructure | CI Compose build/start, upgrade and revision check, parser/OCR smoke, Qdrant hybrid tests, restart without wiping volumes | Infrastructure job green |
| Reproducible synthetic seed | Versioned fixture with hash validation and idempotent real PostgreSQL integration on isolated `chatbot_stage9_ci` | Real DB CI tests green; no operational DB mutated |
| Seven product scenarios | `tests/test_stage9_scenarios.py`: scenario oracle, actual HTTP/SSE and SQLite history, per-scenario status and operational-change flags | Suite green; no business data changes |
| Public/internal and tenant isolation | Stage 3–9 auth/permission/IDOR tests, fail-closed Production without trusted identity, Public/Internal retrieval guard and API input validation | Suite green; no bypass of trust boundary |
| RAG and citations | Stage 5/6/9 real source-scoping tests, citation metadata, malformed source rejection and newly added two-source RAG→SSE→History integration (mocked index and model) | Suite green; **not** proof of semantic correctness of LLM output |
| Streaming integrity | SSE event ordering, terminal persistence on normal completion, missing-evidence bypass and partial LLM output correctly marked failed | Suite green |
| Metrics and limits | Recorded real local 1.7B and isolated retrieval benchmark evidence in `docs/stage-9-validation.md` | Reproducible scripts, observed failures documented without invented throughput |
| Windows parity | User's 2026-11-29 local run on `e5ac86d`: focused suite 50 passed (1 warning); full suite 308 passed / 3 skipped (1 warning); compileall and Alembic history passed; three isolated Compose services healthy | **Passed** for agreed software acceptance; the existing Compose image was not rebuilt on this final commit |

No Stage 9 endpoint or migration changes are introduced by acceptance-only tests.
CI's disposable databases, fake generator and simulated HTTP tests are not evidence of
successful live organizational RAG, a trusted Production identity provider, or production SLA.

## Recorded out-of-gate risks, not false passes

- **Generation answer fidelity: NOT ACCEPTED for Production.** The loaded local model is
  `Qwen3-1.7B-Q4_K_M.gguf`. Correct authorized evidence was supplied, yet
  `hr-leave-2` sometimes returned **1 day** instead of **2 working days**.
  In two follow-up cases / 12 direct samples, baseline was 2/4 and each
  shorter evidence format 3/4; no alternative was consistently correct.
- **Latency and capacity: not an agreed server SLA.** Windows development host is
  CPU-only i7-6700 with roughly 16 GB RAM and observed 3.6 GB free.
  Some cold/retrieval and generation responses took tens of seconds.
  Do not extrapolate these numbers to GPU server throughput.
- **LLM prompt-injection resistance / semantic citation precision: not proven.**
  Unit/API tests enforce backend authorization, structural citations and untrusted-data
  packaging; only separate evaluated responses and adversarial checks can qualify a model.
- **Deployment gate remains separate:** trusted organizational identity and permissions
  must be supplied; production is fail-closed without them. Evaluate a stronger local
  model such as Qwen3-4B-Instruct-2507 *only on an adequately provisioned server*,
  under the same Persian cases, negative controls, exact-unit checks, citation review,
  actual time-to-first-token, throughput and latency targets. No model, reranker,
  sampling default, knowledge collection or production configuration was switched.

## Non-destructive Windows handoff

With the existing virtual environment activated:

```powershell
$Project = 'D:\chatbot-service-llm'
if (-not (Test-Path -LiteralPath $Project)) {
    git clone https://github.com/Amirmahdimtz/chatbot-service-llm.git $Project
    if ($LASTEXITCODE -ne 0) { throw 'Clone failed' }
}
Set-Location $Project
if (git status --porcelain) { throw 'Review local changes before pulling' }
git pull --ff-only origin main
if ($LASTEXITCODE -ne 0) { throw 'Pull failed' }
git rev-parse HEAD
python -m compileall -q src tests
if ($LASTEXITCODE -ne 0) { throw 'Compile failed' }
python -m pytest -q tests/test_stage9_scenarios.py tests/test_stage6_api.py tests/test_stage6_unit.py tests/test_stage9_generation_fidelity.py
if ($LASTEXITCODE -ne 0) { throw 'Stage 9 focused tests failed' }
python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'Full Python suite failed' }
python -m alembic -c src/infrastructure/alembic/alembic.ini history
if ($LASTEXITCODE -ne 0) { throw 'Alembic history failed' }
docker compose --project-name stage5-fa-benchmark ps
```

Do not run destructive resets, drop PostgreSQL databases, delete Qdrant collections,
remove volumes or stop unrelated Windows llama.cpp/Docker workloads. For real
PostgreSQL/Qdrant integration, refer to the existing isolated CI run and the guarded
commands in [Stage 9 validation](stage-9-validation.md). Collect only sanitized
`git rev-parse HEAD`, pytest summaries, Alembic output and Compose service status.
Do not share local credentials or private host paths.

## Verified closure evidence (2026-11-29)

The user performed the following non-destructive checks after a clean
`git pull --ff-only origin main`:

- Git HEAD: `e5ac86d83b5a5133d0dcd42e5705e2eb74db0790`.
- `python -m compileall -q src tests`: passed, exit code 0.
- Focused `test_stage9_scenarios.py`, `test_stage6_api.py`,
  `test_stage6_unit.py`, `test_stage9_generation_fidelity.py`:
  **50 passed, 1 warning** in 24.32 s.
- `python -m pytest -q`: **308 passed, 3 skipped, 1 warning**
  in 81.41 s. Skipped tests were not counted as passed.
  The warning is a `StarletteDeprecationWarning` from
  `fastapi.testclient` regarding `httpx`; a compatibility/dependency
  follow-up, not a failed acceptance test. Do not add `httpx2` without
  validating this project's pinned dependency compatibility.
- `python -m alembic -c src/infrastructure/alembic/alembic.ini history`:
  passed, revision head `20261115_04`. This lists committed migrations;
  it is **not** proof that a local DB received a new migration.
- `docker compose --project-name stage5-fa-benchmark ps`:
  `app` healthy on host `18010`, PostgreSQL healthy on `15442`,
  Qdrant healthy on `16343`. These are already-running local services;
  the app container was not rebuilt on this documentation/test commit.
- Matching GitHub Actions run:
  [46264076711](https://github.com/Amirmahdimtz/chatbot-service-llm/actions/runs/46264076711),
  overall **success**. Python 3.11 and 3.12 each reported
  **308 passed, 3 skipped, 1 warning**; the Windows environment and
  Infrastructure jobs passed, including actual disposable PostgreSQL
  integration, Qdrant integration, migration upgrade, parser smoke and
  non-destructive restart.

**Definition of Done:** Completed for Stage 9 software/benchmark tooling and
synthetic backend acceptance. End-to-end human-vetted generator semantics,
production model selection, authorized organizational identity integration and
server-specific performance remain explicitly **unverified** and are never
presented as passing Stage 9 model-production acceptance. Stage 10 has not
started.

## Status rule

Stage 9 software completion is supported by the evidence above. Documentation-only
closure commits must also receive passing CI before being treated as the final
verified main state. This completion does **not** convert known model mistakes
into successful results or authorize Production deployment.
