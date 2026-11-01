# Day 14 Batch D — Secure Private Publication Audit

Date: 2026-10-31  
Branch: `codex/day-14-private-repository-support`  
Verdict: **PASS for deterministic and isolated persisted scope; live GitHub and authenticated browser acceptance remain pending**

## Scope and safety

Batch D extended the existing, separately human-approved publication flow. It
did not add automatic publication, merge, deployment, or protected-branch
bypass. No live GitHub request, Gemini request, development database mutation,
commit, push, or deployment was performed.

Persisted API tests used the dedicated disposable PostgreSQL database
`devpilot_day14_d_test` on local port `55434` and Redis database 15 on the
dedicated local port `56381`. Provider behavior was deterministic and mocked.

## Confirmed defects and fixes

1. **Private scope was not rechecked by publication mutations.** Publication
   routes now bind the owned run, repository, and connected account and require
   current private `repo` authorization before local publication mutations or a
   GitHub client can be constructed.
2. **PR-only resume trusted stale readiness.** A saved `changes_committed` state
   now rechecks repository write permission, pinned base SHA, exact publication
   branch, branch protection, and the saved commit SHA before PR creation. The
   verified commit evidence is retained when the recheck or PR fails.
3. **Provider errors were generic and could preserve raw text.** Publication
   failures now use stable, sanitized codes for reauthorization, missing scope,
   write denial/organization policy, protection, rate limit, connection/timeout,
   source drift, and branch mismatch. Raw private/provider details are not saved
   or displayed.
4. **Publication UI hid safe 403 recovery details.** The existing workspace now
   maps an allowlist of publication codes to actionable recovery guidance while
   retaining the approval digest, typed `PUBLISH`, and confirmation dialog.

## Security invariants preserved

- The current user must own the workflow, repository row, and connected account.
- Read permission never satisfies write readiness; `push`, `maintain`, or
  `admin` evidence is required by the publisher.
- The approved repository, proposal digest, documentation version, review,
  testing acknowledgement, base branch/SHA, and head branch remain bound.
- A known commit is not repeated after PR failure. Ambiguous mutations remain in
  reconciliation state and are not automatically replayed.
- Expired or invalid approval still fails closed; existing renewal rules are not
  weakened.
- Historical publication evidence remains owner-readable after access loss, but
  new mutations are denied.

## Files changed

- `github/publication.py`
- `backend/app/api/v1/workflows.py`
- `backend/app/services/publication_service.py`
- `backend/app/tests/github/test_publication.py`
- `backend/app/tests/api/test_workflows_api.py`
- `backend/app/tests/api/test_publication_api.py`
- `backend/app/tests/api/test_day14_private_publication_api.py`
- `backend/app/tests/api/test_github_oauth.py` (repeat-safe synthetic fixture)
- `frontend/src/features/workflow/components/PublicationPanel.tsx`
- `frontend/src/features/workflow/utils/publicationError.ts`
- `frontend/src/features/workflow/day14BatchD.test.mjs`
- the Batch D/Day 14 documentation listed in the task

No dependency or database-schema change was required.

## Executed verification

| Check | Result | Evidence |
|---|---|---|
| Focused publisher + publication API | PASS | 25 passed |
| Day 14 OAuth, encryption, ownership, private workflow, publication and GitHub client regressions | PASS | 141 passed, 1 expected live-GitHub skip; deterministic/mocked providers and isolated persistence |
| Full frontend Node suite | PASS | 177 passed |
| Frontend production build | PASS | Vite built 2,084 modules; existing chunk-size warning only |
| Frontend ESLint | PASS | no errors |
| Live private GitHub branch/commit/PR | NOT RUN | prohibited by Batch D |
| Authenticated browser publication recovery | NOT RUN | no authenticated fixture browser was used in this pass |

The focused suite proves: two users may persist independent rows for the same
private GitHub repository ID; a foreign run is denied before client
construction; missing/revoked private scope blocks publication; read-only
permission blocks PR resume; access loss after commit preserves the commit;
branch mismatch/protection fails before PR mutation; prior commit/PR failure,
idempotency, uncertain outcome, approval expiry, digest mismatch, and public
publication regressions remain passing.

One repeat-run fixture defect was reproduced and fixed: a private OAuth test had
used a constant GitHub account ID, which collided with its prior row when the
isolated database was intentionally reused. The fixture now creates a unique
synthetic account identity. The single remaining skip is the explicitly gated
live GitHub integration test (`RUN_LIVE_GITHUB_TESTS=1`), which was not enabled.

## Remaining limitations

- Deterministic mocks do not prove live organization OAuth policy, SSO, or GitHub
  permission behavior. Those require separately approved Batch E fixtures.
- No live GitHub write was performed; a real private branch/PR needs a second,
  explicit authorization and a disposable repository.
- Authenticated responsive/keyboard recovery states remain browser-verification
  pending.
- GitHub's classic `repo` scope remains broad; the explicit disclosure decision
  from earlier Day 14 batches is unchanged.
- Private artifact retention/deletion after access revocation remains a separate
  product-policy decision.

## Batch D verdict

**ACCEPTED for deterministic and isolated persisted scope.** Ownership,
private-scope enforcement, current write checks, exact approval/source/proposal
binding, safe PR-only resume, partial evidence preservation, and cross-account
denial passed. This is not live private GitHub acceptance and does not authorize
Batch E or a real remote write.
