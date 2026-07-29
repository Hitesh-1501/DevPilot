# System Architecture

## Overview

DevPilot is a modular AI-powered engineering platform built with:
- **Frontend**: React 19 + TypeScript + Vite
- **Backend**: FastAPI + PostgreSQL + Redis
- **AI Engine**: LangGraph + OpenAI + Specialized Agents
- **Integration**: GitHub API + Webhooks

## Architecture Layers

### Frontend (React/TypeScript)
- Component-based UI with feature modules
- State management with Zustand
- Routing with React Router v7
- Data fetching with TanStack Query

### Backend API (FastAPI)
- RESTful API with modular router design
- Database abstraction with SQLAlchemy ORM
- Background job queue with Celery
- Caching layer with Redis

### AI/LLM Layer (LangGraph)
- Multi-agent orchestration
- Specialized agents for different domains
- Prompt management and templates
- Memory and context persistence

### Integration Layer
- GitHub OAuth and API integration
- Webhook receivers for GitHub events
- Repository and issue data sync

## Module Organization

See individual module documentation for detailed architecture.
