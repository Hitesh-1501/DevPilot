# Final Batch D3 Security Acceptance Matrix

| Control | Evidence | Result | Remaining limitation |
|---|---|---|---|
| Authentication and session ownership | Auth/API/full persisted suite | PASS | Live expiry/account-switch browser flow pending |
| OAuth replay/state/handoff | Redis atomicity and OAuth tests in full suite | PASS | Live provider consent/revocation pending |
| OAuth token confidentiality | AES-GCM cipher/rotation and sanitized error tests | PASS | Production key custody is operational responsibility |
| Production configuration | 9 new fail-closed settings tests | PASS | Real deployment environment not inspected |
| Account/repository isolation | Full private/public API and service regressions | PASS | Live organization policy pending |
| Source SHA/task/file scope | Workflow, source-binding, path and patch tests | PASS | Live private source reads pending |
| AI output/prompt/knowledge trust | Schema, patch, knowledge and reuse regressions | PASS | Live model behavior not invoked |
| Container limits | Existing deterministic runner-contract tests | PASS | Heavy real language images deferred |
| Plan approval | Persisted decision/digest regressions | PASS | Authenticated browser approval pending |
| Publication approval and `PUBLISH` | Publication API/frontend tests | PASS | No real remote write executed |
| Ambiguous remote write | Reconciliation/idempotency tests | PASS | Live GitHub uncertainty pending |
| Private Knowledge Base | Policy-required fail-closed tests | PASS | Retention policy not approved |
| CORS trusted origins | Production wildcard/empty-origin validation | PASS | Reverse-proxy configuration pending |
| Error/log sanitization | GitHub/application handler and security regressions | PASS | Production log sink inspection pending |
| Tracked secrets/artifacts | `git ls-files` sensitive/generated path check | PASS | Does not replace repository secret-scanning service |
| JavaScript advisories | `npm audit --offline` | PASS (cache-limited) | Online/current advisory feed not used |
| Python advisories | Tool availability check | BLOCKED | `pip-audit` absent; isolated backend venv incomplete |

No P0 defect remains open in the executed deterministic scope.
