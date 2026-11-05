# AI Workflows

## Implemented orchestration boundary

DevPilot does not use one long-running graph for the complete product workflow.
LangGraph prepares the approved plan for execution through repository analysis,
task breakdown and coordinator stages. FastAPI services then execute coding,
impact, controlled testing, review, documentation and reporting through a
persisted transition contract and durable, idempotent execution attempts.

Authorization, plan approval, file scope, source revision, cancellation and
publication approval are deterministic service checks, never LLM decisions.

## Agents

### Coordinator Agent
Manages the flow and orchestrates other agents.

### Repository Analyzer
Analyzes repository structure, dependencies, and codebase.

### Issue Analyzer
Analyzes and categorizes issues, identifies patterns.

### Engineering Planner
Generates engineering plans and task breakdowns.

### Task Breakdown
Breaks down complex tasks into smaller, actionable items.

### Scoping Agent
Determines scope and complexity of features/issues.

### Coding and post-change agents
Coding creates reviewable local proposals from trusted repository baselines.
Impact Analysis derives bounded evidence, Testing uses only approved isolated
runners, and Review/Documentation consume saved proposal evidence. Reporting
creates versioned evidence-linked artifacts from persisted outcomes.

### Knowledge Base
Only eligible human-reviewed terminal evidence from public repositories may be
ingested. Retrieval is account/repository scoped and treated as untrusted
supplemental context. Private-repository ingestion is disabled pending explicit
approval of `docs/sprint/day-15/DAY_15_KNOWLEDGE_RETENTION_POLICY_PROPOSAL.md`.

## LLM configuration

The active provider and model come from validated application configuration.
Gemini is the implemented production provider; tests use deterministic mock
clients and must not call paid providers. Timeouts and structured-output bounds
are enforced by the shared LLM client contracts.

## Prompt Management

Prompts are stored in `ai/prompts/`. Model output remains untrusted and is
schema-validated before it can affect persisted workflow state.

## State, context and evidence

- PostgreSQL is authoritative for plans, runs, attempts, proposals, stages,
  decisions, reports and knowledge records.
- Redis supports bounded cache/coordination concerns but is not authoritative.
- Repository context is source-revision pinned and size bounded.
- Reports and knowledge records retain explicit provenance digests.
- The current Knowledge Base uses bounded persisted records; it does not claim a
  vector-embedding implementation.
