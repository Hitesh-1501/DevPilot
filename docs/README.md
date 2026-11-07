# DevPilot documentation index

This directory contains current technical guidance and historical sprint
evidence for DevPilot. Application source and verified tests remain the source
of truth when an older audit describes a previous checkout.

## Current contributor documentation

| Area | Canonical entry point |
|---|---|
| Development setup and safe test boundaries | [Developer guide](developer-guide/README.md) |
| System boundaries and component ownership | [Architecture](architecture/README.md) |
| HTTP API discovery and authentication | [API guide](api/README.md) |
| Database models and diagrams | [Database](database/README.md) |
| AI orchestration and evidence rules | [AI workflows](ai/README.md) |
| Final stabilization status | [Final stabilization plan](sprint/final-stabilization/FINAL_STABILIZATION_PLAN.md) |
| Final-year report artifacts | [Report index](report/README.md) |

The permanent repository rules are in [`AGENTS.md`](../AGENTS.md). Product
requirements, quality/safety rules, UI behavior, and visual rules are maintained
in the local `DevPilotAI_resouces` reference set used by the project team.

## Verification evidence

- `sprint/final-stabilization/` contains the current release-stabilization audits
  and acceptance matrices.
- `sprint/day-16/` through `sprint/day-18/` contain the Knowledge Base foundation,
  reuse, UI integration, and remaining-verification evidence.
- `sprint/day-14/` and `sprint/day-15/` contain the current private-repository,
  lifecycle, orchestration, reporting, and security evidence.
- Earlier `sprint/day-*` directories are immutable historical implementation
  records. Their status statements apply to the recorded revision, not
  automatically to the current branch.

## Historical material

- [`archive/legacy-setup-summary.md`](archive/legacy-setup-summary.md) records the
  initial scaffold. It is retained for provenance and must not be used as a
  current setup checklist.
- Sprint screenshots and report diagrams are retained because acceptance reports
  and the final-year report cite them.

## Documentation maintenance rules

1. Update the closest canonical guide instead of creating another general README.
2. Put batch-specific evidence under the matching sprint directory.
3. Label blocked, mocked, fixture-only, and live verification distinctly.
4. Do not rewrite historical audit results when current behavior changes; add a
   current audit and link it from this index.
5. Do not store credentials, private repository contents, generated build output,
   or local environment artifacts in documentation.
