# Diagram sources

Each diagram has an editable SVG and a 300-dpi-tagged PNG. The SVG contains vector shapes, connectors and editable text. `../work/make_diagrams.py` is the editable generator; it uses Pillow, not an application dependency.

| File stem | Report figure | Purpose |
|---|---|---|
| system_architecture | 4.1 | Browser, API, service, persistence, provider and approval boundaries |
| module_architecture | 4.2 | Implemented module responsibilities |
| dfd_context | 4.3 | External data exchanges |
| dfd_level1 | 4.4 | Logical processes and actual data stores |
| use_cases | 4.5 | Supported developer actions |
| oauth_onboarding | 4.6 | OAuth state, handoff and initial repository configuration |
| analysis_planning | 4.7 | Structured results, saved versions and plan decisions |
| agent_dependency | 4.8 | Preparation, task methods, dependency outcomes and explicit later actions |
| er_identity | 4.9 | Identity, repository, issue and notification entities |
| er_workflow | 4.10 | Plan, workflow, review, documentation and publication entities |
| coding_lifecycle | 5.1 | Trusted originals, validation, proposals and review |
| publication_sequence | 5.2 | Plan approval and separate final publication authorization |
| workflow_states | 5.3 | Run states, task failures, cancellation and eligible recovery |
| testing_review | 6.1 | Proposed checks, bounded execution, truthful results and review |

ER arrows show maximum cardinalities; optional child rows may be absent. Cross-figure foreign keys are listed in each entity and the report's entity table. Tasks and proposals are JSONB structures, not invented relational tables.

Separate complete-user activity/sequence figures are consolidated into the dependency, proposal and publication views. A calendar Gantt is omitted because no agreed dated allocation was supplied. These are documented consolidations, not claims that missing implementation evidence exists.
