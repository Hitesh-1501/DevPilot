# Day 15 Batch B.1 Acceptance Matrix

Date: 2026-11-02

| Acceptance requirement | Evidence | Result |
|---|---|---|
| Read-only collaborator can generate a proposal | Persisted workflow API test uses repository metadata with `pull: true`, `push: false`; proposal completes | PASS |
| Coding makes no GitHub writes | Fake client rejects any POST/PATCH; mutation list remains empty | PASS |
| Existing future remote branch does not block coding | Branch-intent unit test exposes an existing branch response that is never queried | PASS |
| Revoked source read access fails closed | Persisted workflow API test records `GITHUB_PERMISSION_REQUIRED` before LLM generation | PASS |
| Pinned source SHA remains mandatory | Existing branch isolation and full workflow regressions | PASS |
| Trusted originals and exact task scope remain mandatory | Full workflow API regressions and existing patch validation tests | PASS |
| Publication requires current write permission | Existing persisted permission-denial test; no remote mutation | PASS |
| Publication rejects a target branch collision before mutation | Persisted publication prepare test; sanitized 409; no mutation | PASS |
| Mixed workflow has a valid proposal digest | Persisted inspection + code + post-change lifecycle test | PASS |
| Only validated code appears in changed files | Mixed test returns exactly the code proposal path | PASS |
| Reviewed inspection identity is bound | Exact task, plan, source SHA and scope validation in snapshot plus persisted foreign-binding test | PASS |
| Inspection artifact content is digest-bound | Changing a reviewed observation changes proposal digest and makes review/draft stale | PASS |
| Existing approval cannot authorize changed findings | Old approval digest returns 409 after artifact change | PASS |
| Inspection-only workflow cannot publish | Persisted lifecycle has no proposal digest and explicit code-proposal blocker | PASS |
| Unreviewed/malformed/stale inspection rejected | Schema/status/binding validation plus workflow review regressions | PASS |
| Code-only workflow remains compatible | Full publication API regression file | PASS |
| Cross-account ownership remains enforced | Full workflow/publication API and Day 14 private publication regressions | PASS |
| Public/private publication safeguards remain intact | 75 workflow/publication API tests + 12 private publication tests | PASS |
| UI does not claim a remote branch | Frontend contract test, full 179-test suite, build and lint | PASS |

## Final verdict

**PASS — Batch B.1 is accepted for its deterministic and isolated persisted
scope.** No live provider or GitHub acceptance is claimed.

