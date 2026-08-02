# 🗄️ DevPilot Database Documentation

## Overview

This directory contains the complete database architecture and design documentation for **DevPilot**.

The database is designed using **PostgreSQL** with a modular architecture that supports scalability, maintainability, and future feature expansion.

---

# Technology Stack

| Component | Technology |
|------------|------------|
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migration Tool | Alembic |
| Database Driver | Psycopg 3 |
| Framework | FastAPI |
| Language | Python |

---

# Database Design Goals

The database has been designed using the following principles:

- UUID Primary Keys
- PostgreSQL Relational Database
- Normalized Database Design
- Strong Foreign Key Relationships
- Modular Architecture
- JSONB Support
- TIMESTAMPTZ for UTC timestamps
- Scalable AI-ready architecture
- Repository Pattern compatible

---

# Database Documentation

This folder contains seven database diagrams that explain every part of the DevPilot backend.

---

# 1. Complete Database Schema

This is the master schema of the application.

It contains every major business entity including:

- Users
- Projects
- GitHub Repositories
- Issues
- Engineering Plans
- Tasks
- Pull Requests
- Reports
- AI Sessions
- Notifications
- Execution History

**Purpose**

- Overall database structure
- Main tables
- Foreign key relationships
- High-level architecture

![Database Schema](./database-schema.png)

---

# 2. Entity Relationship Diagram (ER Diagram)

The ER Diagram focuses specifically on relationships between entities.

It explains:

- One-to-One Relationships
- One-to-Many Relationships
- Parent Tables
- Child Tables
- Foreign Key Mapping

**Purpose**

- Database normalization
- Relationship understanding
- Model development reference

![Entity Relationship Diagram](./er-diagram.png)

---

# 3. Database Table Relationship Diagram

This diagram explains the overall flow between tables.

It focuses on:

- Parent → Child hierarchy
- Data flow
- Table dependencies
- Primary Keys
- Foreign Keys

**Purpose**

- Application data flow
- Repository layer planning
- Backend development reference

![Table Relationship Diagram](./table-relationship-diagram.png)

---

# 4. Authentication Module

This module handles authentication and user management.

## Features

- User Registration
- Login
- JWT Authentication
- OAuth Accounts
- Sessions
- Refresh Tokens

### Main Tables

- Users
- OAuth Accounts
- Sessions
- Refresh Tokens

**Purpose**

Authentication and authorization.

![Authentication Schema](./authentication-schema.png)

---

# 5. AI Module

This module powers DevPilot's AI features.

## Features

- AI Sessions
- AI Conversations
- Prompt History
- Long-Term Memory
- Agent Execution
- Execution Logs

### Main Tables

- ai_sessions
- ai_conversations
- prompt_history
- memory
- agent_execution
- execution_logs

**Purpose**

Support AI workflows, conversation history, memory management, and execution tracking.

![AI Module](./ai-module-schema.png)

---

# 6. GitHub Integration Module

This module manages GitHub synchronization.

## Features

- Repository Sync
- Branch Management
- Commit History
- Pull Requests
- Issues
- Webhooks

### Main Tables

- repositories
- branches
- commits
- pull_requests
- issues
- webhooks

**Purpose**

Store GitHub metadata and synchronize repositories.

![GitHub Module](./github-module-schema.png)

---

# 7. Analytics Module

The Analytics module tracks application activity and reporting.

## Features

- Reports
- Usage Analytics
- Dashboard Metrics
- Execution Logs
- Error Logs

### Main Tables

- reports
- usage_analytics
- execution_logs
- error_logs
- dashboard_metrics

**Purpose**

Measure application usage, AI performance, errors, and reporting.

![Analytics Module](./analytics-schema.png)

---

# Database Architecture

The complete architecture is divided into the following modules.

```
Authentication
        │
        ▼
Users
        │
        ▼
Projects
        │
        ▼
Repositories
        │
        ▼
Issues
        │
        ▼
Engineering Plans
        │
        ▼
Tasks
        │
        ▼
Reports

───────────────

AI Module

AI Sessions
        │
        ▼
Conversations
        │
        ▼
Memory
        │
        ▼
Agent Execution

───────────────

GitHub Module

Repositories
        │
        ▼
Branches
        │
        ▼
Commits
        │
        ▼
Pull Requests

───────────────

Analytics Module

Reports
        │
        ▼
Usage Analytics
        │
        ▼
Execution Logs
        │
        ▼
Dashboard Metrics
```

---

# Database Development Workflow

```
Requirements

        │

        ▼

Database Design

        │

        ▼

Entity Relationship Diagram

        │

        ▼

SQLAlchemy Models

        │

        ▼

Alembic Migrations

        │

        ▼

PostgreSQL Tables

        │

        ▼

Repository Layer

        │

        ▼

Service Layer

        │

        ▼

REST APIs

        │

        ▼

Frontend Integration
```

---

# Naming Conventions

## Primary Keys

- UUID

## Foreign Keys

- UUID Reference

## Timestamps

- TIMESTAMPTZ

## Metadata

- JSONB

## Passwords

- Hashed using bcrypt

---

# Current Progress

| Module | Status |
|----------|--------|
| Project Planning | Completed |
| System Architecture | Completed |
| Database Design | Completed |
| Complete Database Schema | Completed |
| Entity Relationship Diagram | Completed |
| Table Relationship Diagram | Completed |
| Authentication Module | Completed |
| AI Module | Completed |
| GitHub Module | Completed |
| Analytics Module | Completed |
| PostgreSQL Setup | Completed |
| SQLAlchemy Setup | Completed |
| Database Connection | Completed |
| SQLAlchemy Models | Next |
| Alembic Migrations | Pending |
| Repository Layer | Pending |
| Service Layer | Pending |
| REST APIs | Pending |

---

# Next Development Phase

The next milestone is backend implementation.

Planned order:

1. SQLAlchemy Models
2. Alembic Migrations
3. Repository Layer
4. Service Layer
5. Authentication APIs
6. GitHub APIs
7. AI APIs
8. Analytics APIs
9. Frontend Integration

---

# Author

**DevPilot**

AI Engineering Platform

---

Last Updated: **August 2026**