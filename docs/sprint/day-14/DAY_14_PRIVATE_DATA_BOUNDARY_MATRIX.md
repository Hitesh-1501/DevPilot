# Day 14 Private Data Boundary Matrix

| Operation | Private data | Boundary / capability | AI disclosure / persisted metadata | Safe failure | Status |
|---|---|---|---|---|---|
| Saved issue/history read | Saved issue and owned history | Authenticated user + account/repository ownership | None; no provider call | Foreign repository is denied without confirming existence | Implemented; persisted API pending |
| Issue synchronization | Live issue metadata/body | Ownership, available repository, private `repo` scope, live issue request | None | Bounded auth/permission/rate/connection codes | Implemented; live pending |
| Live comments | Private comments | Same binding and live issue capability | None until analysis authorization | Revocation fails closed; no raw GitHub body in error | Implemented |
| AI disclosure status | Category/provider metadata only | User/account/repository binding | Authorization ID, visibility, provider, categories, action/time | Invalid/foreign ID denied | Implemented |
| Issue analysis | Issue/body/comments/repository metadata | Current access + pinned ref + bound authorization when an external provider is configured | Analysis references authorization; source SHA remains on analysis | Missing disclosure `428`; revoked access fails closed | Implemented; DB/API pending |
| Engineering planning | Saved analysis, tree paths, inferred plan | Current access + latest completed authorized analysis + pinned SHA | Reuses the source analysis authorization; plan retains SHA | Legacy/unbound private analysis requires new analysis | Implemented |
| Repository understanding | Tree and bounded authorized excerpts | Owned run, current access, approved plan and pinned SHA | Bound through run's source analysis | No stale/guessed original | Existing controls strengthened at route boundary |
| Coding Agent | Trusted originals and task context | Owned run, current access, dependency/scope/path guards, pinned SHA | Bound through approved plan/analysis | Revocation stops execution/retry | Implemented at API boundary; deterministic workflow regression pending |
| Testing/post-change | Trusted workspace/proposals/evidence | Owned run, current access, workspace/source digests | Bound through run | Revocation stops remote-dependent continuation | Implemented at API boundary; Day 13 heavy checks deferred |
| Historical workflow | Saved summaries/diffs/events | Owning user/account/repository only | Existing saved evidence | Read-only evidence survives revocation | Implemented structurally |
| Publication | Proposed changes and publication evidence | Existing separate human approval/digest/write checks | No Batch C change | Existing safety behavior preserved | Deferred to Batch D |

No boundary stores OAuth tokens, encryption keys, raw prompts, full private
files or comments as authorization metadata.

