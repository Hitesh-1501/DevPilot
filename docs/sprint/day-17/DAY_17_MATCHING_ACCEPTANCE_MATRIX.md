# Day 17 Matching Acceptance Matrix

Date: 2026-11-05

| Requirement | Executed evidence | Verdict |
|---|---|---|
| Normalized title matching | exact and partial deterministic token tests | PASS |
| Label matching | component score and API fixture | PASS |
| Reviewed keyword matching | bounded component score | PASS |
| Evidence freshness | stale workflow evidence disappears from candidates | PASS |
| Source metadata | exact revision, same branch and different source outcomes | PASS |
| Unrelated no-match | billing issue returned zero upload candidates | PASS |
| Duplicate/similar issue | separate same-repository issue matched prior reviewed issue | PASS |
| Stable ordering | immutable UUID tie-break test and repeated identical API response | PASS |
| Bounded retrieval | 40 candidate, 10 response and 3 selection bounds | PASS |
| Exact provenance | API candidate included report, issue, source, review and publication citations | PASS |
| Score explanations | component breakdown and human-readable reasons returned | PASS |
| Stale record exclusion | changed workflow evidence returned zero candidates | PASS |
| Revoked/unavailable repository | `GITHUB_REPOSITORY_UNAVAILABLE` before retrieval | PASS |
| Foreign-account isolation | sanitized `403 REPOSITORY_ACCESS_DENIED` | PASS |
| Private policy block | `PRIVATE_KNOWLEDGE_POLICY_REQUIRED` | PASS |
| Prompt-like text | treated as bounded normalized data, never executed | PASS |
| No embeddings/vector database | source inspection; pure PostgreSQL + deterministic scorer | PASS |
| Browser rendering | scheduled for Day 18 | NOT RUN |

Overall matching verdict: **PASS for deterministic persisted scope**.

