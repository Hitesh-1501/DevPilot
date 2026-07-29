# AI Workflows

## Agent Architecture

DevPilot uses LangGraph for multi-agent orchestration with specialized agents for different tasks:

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

## LLM Configuration

- **Model**: GPT-4
- **Temperature**: 0.7
- **Max Tokens**: 2000

## Prompt Management

Prompts are stored in `ai/prompts/` and can be customized per agent.

## Memory & Context

Context is maintained using:
- In-memory cache
- Redis for distributed sessions
- Vector embeddings for semantic search
