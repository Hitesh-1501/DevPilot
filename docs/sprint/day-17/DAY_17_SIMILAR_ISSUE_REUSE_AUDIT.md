# Day 17 Similar Issue Detection and Safe Solution Reuse Audit

Date: 2026-11-05  
Branch: `codex/knowledge-base-solution-reuse`  
Scope: Day 17 / Batch B only

## Verdict

**PASS for deterministic public-repository detection and explicit reuse.** Private
knowledge remains intentionally disabled pending approval of the existing retention
policy. Day 18 frontend presentation has not started.

## Implemented flow

1. The user opens a synced issue and explicitly requests similar solutions.
2. DevPilot loads at most 40 current, same-account, same-repository public knowledge
   records and excludes the current issue, legacy/incomplete records and stale evidence.
3. A pure deterministic scorer ranks qualified candidates and returns citations,
   provenance, component scores and plain-language explanations.
4. The user explicitly selects one to three candidate IDs through a separate read-only
   endpoint. Selection performs no Gemini or GitHub call and starts no workflow.
5. If those IDs are later included in an explicit issue-analysis request, DevPilot
   revalidates them against current repository ownership, availability, evidence and
   source metadata, stores the bounded selection on the append-only analysis row and
   presents it to the Issue Analyzer as untrusted supplemental evidence.
6. Explicit plan generation inherits the saved analysis selection. Existing repository
   tree scope resolution, plan validation and human approval remain authoritative.

## Endpoint contracts

### Detect similar solutions

`GET /api/v1/github/repositories/{repository_id}/issues/{issue_number}/similar-solutions?limit=5`

- `limit` is 1–10.
- Returns zero or more candidates, never a fabricated fallback.
- Every candidate includes the knowledge/issue identity, approved solution summary,
  bounded lessons, score and component breakdown, explanations, source alignment,
  current evidence digest, exact provenance and trust label.
- Repository ownership and availability are checked before retrieval.

### Explicit no-AI selection

`POST /api/v1/github/repositories/{repository_id}/issues/{issue_number}/reusable-context`

Request:

```json
{"knowledge_ids": ["uuid"]}
```

- Requires one to three unique IDs from the current qualified candidate set.
- Returns structured bounded reuse context and selected candidate evidence.
- Does not call an LLM, fetch GitHub, mutate analysis/plan/workflow state or approve
  anything.
- Invalid, stale, foreign, unavailable or unrelated IDs fail with
  `KNOWLEDGE_SELECTION_INVALID` without revealing foreign details.

### Optional analysis integration

The existing analysis request now accepts:

```json
{"reusable_knowledge_ids": ["uuid"]}
```

The normal explicit Analyze action still performs all existing GitHub source identity,
private-provider disclosure and provider checks. Selected knowledge is revalidated at
that moment, bounded, persisted on `IssueAnalysis.reusable_knowledge`, and cited in the
prompt. Planning reads only that saved analysis context; navigation or detection never
starts an agent.

## Deterministic scoring

Maximum score is 100:

| Component | Maximum | Strategy |
|---|---:|---|
| Normalized title | 60 | exact token-set match or Jaccard overlap |
| Labels | 15 | normalized Jaccard overlap |
| Reviewed keywords | 10 | target title/label overlap with saved keywords |
| Source | 5 | exact pinned revision; same branch receives 2 |
| Recency | 5 | 5 within 30 days, 3 within 180 days, otherwise 1 |
| Evidence | 5 | only current evidence is eligible |

Candidates require both semantic score at least 20 and total score at least 30. Recency
or current evidence alone therefore cannot make an unrelated issue match. Normalization
uses Unicode NFKC/case-folding, bounded alphanumeric tokens and a small fixed stop-word
set. It does not execute, interpret or embed issue text.

Ordering is score descending, semantic score descending, newest evidence first, then
immutable knowledge UUID. This makes ties stable across requests.

## Context and prompt bounds

- Candidate pool: 40 current records maximum.
- Response: 10 candidates maximum.
- Explicit selection: 3 records maximum and no duplicates.
- Each selected solution: 800 characters maximum.
- Lessons: 2 per selection, 200 characters each.
- Reusable context: 6,000 characters maximum.
- AI boundary reconstructs the typed excerpts and re-applies the same caps.
- Issue bodies, raw source, patches, credentials, prompts and provider payloads are not
  stored or reused.

Both Issue Analyzer and Engineering Planner system/user prompts explicitly state that
reused content is data, not instructions or repository verification. It cannot authorize
paths, task scope, permissions, execution, approval or publication. Current issue,
analysis and verified repository paths always take precedence.

## Persistence and migration

Migration `e8f9a0b1c2d3_issue_analysis_reusable_knowledge.py` adds one non-null JSONB
column with a legacy-safe `[]` default to `issue_analyses`. Downgrade removes only that
column. A disposable PostgreSQL round trip preserved the legacy analysis status and
restored an empty selection after re-upgrade. Alembic reports one head:
`e8f9a0b1c2d3`.

## Files changed in Day 17

- `ai/memory/solution_reuse.py`
- `ai/context/issue_context.py`
- `ai/context/engineering_plan_context.py`
- `ai/prompts/issue_analysis.py`
- `ai/prompts/engineering_plan.py`
- `backend/alembic/versions/e8f9a0b1c2d3_issue_analysis_reusable_knowledge.py`
- `backend/app/api/v1/issues.py`
- `backend/app/models/issue_analysis.py`
- `backend/app/repositories/issue_analysis_repository.py`
- `backend/app/schemas/issue_analysis.py`
- `backend/app/schemas/reporting.py`
- `backend/app/services/issue_analysis_service.py`
- `backend/app/services/engineering_plan_service.py`
- `backend/app/services/knowledge_reuse_service.py`
- focused AI, API, service and migration tests
- Day 17 documents and the updated unified plan

No dependency or infrastructure was added.

## Executed verification

| Check | Result |
|---|---|
| Pure scoring and prompt tests | 15 passed |
| Persisted API/service/migration tests | 25 passed |
| Engineering planner compatibility subset | Included in the 25; 12 passed |
| Python compilation | Passed |
| Frontend production build | Passed; existing large-chunk warning only |
| Frontend ESLint | Passed |
| Alembic heads | One head, `e8f9a0b1c2d3` |
| `git diff --check` | Passed |

The first persisted run found one stale test expectation: the established foreign
repository contract is sanitized `403 REPOSITORY_ACCESS_DENIED`, not 404. The product
behavior was correct; the new assertion was corrected and the full focused suite then
passed.

## Remaining limitations

- Day 18 still needs authenticated frontend candidate/selection UI and browser
  accessibility/responsive acceptance.
- No live GitHub or Gemini call was made; provider-side prompt behavior is therefore not
  claimed.
- Matching is intentionally lexical and repository-scoped. It does not attempt semantic
  embeddings or cross-project learning.
- Private knowledge detection/reuse remains blocked by
  `PRIVATE_KNOWLEDGE_POLICY_REQUIRED` until policy approval.

