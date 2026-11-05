# Day 15 Batch D Acceptance Matrix

Date: 2026-11-05

| Requirement | Executed evidence | Verdict |
|---|---|---|
| Evidence-linked report artifact | Exact run/plan/source/task/post-change/publication payload and digest persisted | PASS |
| Truthful failure/pending/not-run | Deterministic agent regression | PASS |
| Versioning and stale-evidence avoidance | Same digest idempotent; changed saved evidence produced v2 | PASS |
| Stale report read | Changed evidence returned `REPORT_ARTIFACT_STALE` until explicit v2 generation | PASS |
| Report ownership | Foreign account received 404 | PASS |
| Duplicate/concurrent artifact defense | Database unique digest/version plus conflict reconciliation | PASS |
| Public knowledge eligibility | Human-reviewed, published terminal fixture ingested | PASS |
| Inspection/source retention avoided | Only bounded summary/keywords/provenance stored | PASS |
| Duplicate knowledge ingestion | Repeated POST returned the same row | PASS |
| Repository/account isolation | Foreign repository query returned zero rows | PASS |
| Revocation behavior | Unavailable repository returned zero rows | PASS |
| Retrieval bounds | 1–10 result bound, 200-char query, first eight terms | PASS |
| Prompt-like query scope escalation | Query could not alter repository/account predicate | PASS |
| Supplemental trust label | Response explicitly says retrieval cannot authorize scope/action | PASS |
| Private ingestion | Disabled with policy-required error | BLOCKED — policy approval required |
| Private retention/deletion | Not implemented | BLOCKED — policy approval required |
| npm / requirements diffs | Existing and deterministic tests | PASS |
| pyproject / Go / Cargo / Maven diffs | Valid before/after parameterized tests | PASS |
| Malformed manifest | Explicit malformed diagnostic, no dependency inference | PASS |
| Gradle/lockfile handling | Explicit unsupported evidence | PASS |
| Migration round trip | Disposable `devpilot_db_pytest_test` downgrade/re-upgrade | PASS |
| Existing publication safety | 25-reporting/application/publication test run passed | PASS |
| Frontend build/lint | Both passed | PASS |
| Full frontend Node suite | 177 passed, 2 pre-existing workflow-state failures | FAIL |
| Live GitHub/AI | Prohibited | NOT RUN |
| Authenticated browser | Deferred to Batch E | NOT RUN |

Overall: **PARTIAL ACCEPTANCE**. The authorized deterministic public scope passes;
private knowledge remains intentionally blocked and two existing frontend assertions
must be reconciled in Batch E.
