# DevPilot Architecture Documentation

> This document provides a complete overview of the DevPilot system architecture, including system design, frontend architecture, backend architecture, AI architecture, authentication workflow, and module dependencies.

---

# Table of Contents

1. High-Level System Architecture
2. Frontend Architecture
3. Backend Architecture
4. AI Architecture
5. GitHub OAuth Flow
6. Module Dependency Diagram
7. Technology Stack
8. Architecture Principles

---

# 1. High-Level System Architecture

## Overview

The High-Level System Architecture illustrates how every major component of DevPilot communicates.

The platform follows a layered architecture where:

- React provides the frontend.
- FastAPI exposes REST APIs.
- Business Services contain the application logic.
- LangGraph prepares the bounded pre-coding workflow; persisted backend services
  orchestrate coding, downstream validation, reporting and publication.
- PostgreSQL stores application data.
- GitHub and AI providers are integrated through secure APIs.

---

## Architecture Diagram

<p align="center">

<img src="./images/high-level-system-architecture.png" width="100%"/>

</p>

---

## Main Components

### Frontend

- React
- TypeScript
- Tailwind CSS
- Zustand
- TanStack Query

### Backend

- FastAPI
- REST APIs
- JWT Authentication
- Business Services

### AI Layer

- LangGraph
- Multi-Agent Workflow

### Database

- PostgreSQL

### External Services

- GitHub OAuth
- GitHub REST API
- Gemini API
- OpenAI API

---

# 2. Frontend Architecture

## Overview

The frontend is designed using a modular, feature-based architecture to maximize scalability and maintainability.

---

## Architecture Diagram

<p align="center">

<img src="./images/frontend-architecture.png" width="100%"/>

</p>

---

## Layers

### Providers

- Theme Provider
- Authentication Provider
- Query Provider

### Routing

- Public Routes
- Protected Routes

### Feature Modules

- Authentication
- Dashboard
- Repository
- Issues
- Engineering Plan
- Reports
- Notifications
- Profile
- Settings

### Shared Components

Reusable UI components used across the application.

### State Management

- Zustand

### Server State

- TanStack Query

### API Layer

- Axios

---

# 3. Backend Architecture

## Overview

The backend follows a layered architecture based on FastAPI.

Each layer has a single responsibility.

---

## Architecture Diagram

<p align="center">

<img src="./images/backend-architecture.png" width="100%"/>

</p>

---

## Layers

### API Gateway

- FastAPI
- Swagger
- OpenAPI

### Authentication Layer

- JWT Authentication
- GitHub OAuth
- Authorization

### Business Services

- Authentication Service
- Repository Service
- Issue Service
- Engineering Plan Service
- AI Service
- Report Service

### AI Engine

- LangGraph
- Coordinator Agent
- Specialized Agents

### Repository Layer

Implements the Repository Pattern for database operations.

### Database

- PostgreSQL

---

# 4. AI Architecture

## Overview

DevPilot uses a hybrid, persisted multi-agent architecture. LangGraph executes
repository understanding, task breakdown and coordinator preparation after an
approved plan. Backend services own coding, impact analysis, controlled testing,
review, documentation, reporting and publication. Both paths use the same
persisted stage-transition contract and durable execution-attempt leases.

Authorization, ownership, source pinning and both human approval gates are
service/API decisions. They are never delegated to an LLM or inferred from a
selected frontend screen.

---

## Architecture Diagram

<p align="center">

<img src="./images/ai-architecture.png" width="100%"/>

</p>

---

## AI Agents

- Coordinator Agent
- Repository Analyzer
- Issue Analyzer
- Engineering Planner
- Task Breakdown
- Coding Agent
- Testing Agent
- Review Agent
- Documentation Agent
- Reporting Agent

---

## Shared AI Components

- Prompt Library
- `DevPilotState` and deterministic stage transitions
- Persisted execution attempts with bounded leases and replay protection
- Account/repository-scoped solution knowledge (public repositories only)
- Evidence-linked, versioned report artifacts

---

## AI Providers

- Gemini is the configured production provider.
- Deterministic mock clients are used by automated tests.
- Other providers shown in settings are unavailable until an implemented
  provider adapter and configuration contract exist.

---

# 5. GitHub OAuth Flow

## Overview

GitHub OAuth is used to authenticate developers securely and synchronize repository information.

---

## Authentication Diagram

<p align="center">

<img src="./images/github-oauth-flow.png" width="100%"/>

</p>

---

## Flow

1. User clicks **Continue with GitHub**
2. Redirect to GitHub OAuth
3. User grants permission
4. Authorization Code returned
5. Backend exchanges code for Access Token
6. Fetch GitHub Profile
7. Fetch Repositories
8. Create or Update User
9. Generate JWT
10. Redirect to Dashboard

---

## Security

- OAuth 2.0 Authorization Code Flow
- JWT Authentication
- Refresh Tokens
- HTTPS

---

# 6. Module Dependency Diagram

## Overview

The Module Dependency Diagram shows how every backend module communicates with each other.

---

## Diagram

<p align="center">

<img src="./images/module-dependency-diagram.png" width="100%"/>

</p>

---

## Core Modules

- Authentication
- Repository
- Issues
- Engineering Plan
- Workflow
- Reports
- Notifications

---

## AI Modules

- Coordinator Agent
- Repository Analyzer
- Issue Analyzer
- Engineering Planner
- Task Breakdown
- Coding Agent
- Testing Agent
- Review Agent
- Documentation Agent
- Reporting Agent

---

## External Integrations

- GitHub OAuth
- GitHub REST API
- Gemini API
- OpenAI API

---

## Database

Stores:

- Users
- GitHub Accounts
- Repositories
- Issues
- Engineering Plans
- Tasks
- AI Sessions
- Reports
- Notifications
- Execution History

---

# 7. Technology Stack

| Layer | Technology |
|---------|------------|
| Frontend | React + TypeScript |
| Styling | Scoped CSS and shared DevPilot design tokens |
| Routing | React Router |
| State | Zustand |
| Server State | TanStack Query |
| Backend | FastAPI |
| AI | LangGraph |
| Database | PostgreSQL |
| Authentication | JWT + GitHub OAuth |
| GitHub Integration | GitHub REST API |
| AI Provider | Gemini (mocked deterministically in tests) |

---

# 8. Architecture Principles

The DevPilot platform is designed around the following principles:

- Modular Architecture
- Feature-Based Frontend
- Layered Backend
- Multi-Agent AI System
- Separation of Concerns
- Repository Pattern
- Dependency Injection Ready
- Secure Authentication
- Scalable Design
- Human-controlled publication and fail-closed authorization
- Evidence provenance and replay-safe execution

---

## Summary

The implemented architecture combines React, FastAPI, PostgreSQL, a bounded
LangGraph pre-coding graph and service-driven persisted execution. Generated
changes remain local proposals until a separate human publication approval and
explicit confirmation. Private Knowledge Base ingestion remains disabled until
the proposed retention policy is approved.
