# Day 17 Reuse Security Matrix

Date: 2026-11-05

| Control | Enforcement | Verification | Verdict |
|---|---|---|---|
| Explicit user selection | separate POST with 1–3 knowledge UUIDs | selection API test | PASS |
| No AI during preview/selection | service is read-only; LLM factory patched to fail if invoked | API test | PASS |
| No workflow/plan auto-start | endpoints only return structured candidates/context | source/API inspection | PASS |
| Account ownership | existing repository ownership guard precedes service | foreign-user test | PASS |
| Same-repository scope | ReportingRepository account/repository predicates | API test | PASS |
| Current availability | route and service fail closed | revoked repository test | PASS |
| Current evidence | report digest recomputed before scoring and selection | stale evidence test | PASS |
| Current source validation | alignment recorded; selected IDs rechecked during Analyze | source mismatch tests | PASS |
| Private-policy enforcement | private repositories fail before candidate retrieval | private API test | PASS |
| Duplicate selection | unique IDs required | 422 regression | PASS |
| Invalid/foreign selection | generic unavailable/stale/out-of-scope error | 409 regression | PASS |
| Context size | per-field caps, max 3, aggregate max 6,000 | schema/service and boundary tests | PASS |
| Prompt injection containment | prompts label excerpts untrusted and forbid instruction following | prompt tests | PASS |
| File/task scope | reuse has no path authority; existing tree resolution remains required | planner regression suite | PASS |
| Plan approval | unchanged human decision/digest contract | source inspection and compatibility tests | PASS |
| Publication approval | untouched separate approval and `PUBLISH` controls | source/diff inspection | PASS |
| Persistence provenance | analysis stores selected IDs, evidence digests, citations and alignment | service test | PASS |
| Legacy analyses | migration default `[]`; rollback/re-upgrade preserves status | migration test | PASS |
| Raw/private content retention | no issue body, source, patch, credential or provider payload reused | schema/source inspection | PASS |
| Live provider behavior | prohibited in this batch | NOT RUN |

Security verdict: **PASS for the authorized deterministic public scope**. Private reuse
remains blocked, and live-provider/browser acceptance remains explicitly unverified.

