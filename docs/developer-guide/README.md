# Developer Guide

## Prerequisites
- Python 3.9+
- Node.js 18+
- PostgreSQL 12+
- Redis 6+

## Getting Started

### 1. Clone & Setup

```bash
git clone https://github.com/yourusername/DevPilot.git
cd DevPilot
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Frontend Setup

```bash
cd frontend
npm install
```

### 4. Environment Variables

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

### 5. Run Development Servers

#### Backend
```bash
cd backend
python -m uvicorn app.main:app --reload
```

#### Frontend
```bash
cd frontend
npm run dev
```

## Project Structure

- `/backend` - FastAPI application
- `/frontend` - React/TypeScript application
- `/ai` - LangGraph agents and LLM workflows
- `/github` - GitHub API integration
- `/shared` - Shared utilities and models
- `/infrastructure` - Docker, K8s, deployment configs
- `/docs` - Documentation
- `/tests` - Test suites

## Code Style

- Python: Black, isort, flake8
- TypeScript: ESLint, Prettier
- Pre-commit hooks are configured

## Testing

```bash
# Backend tests
cd backend && pytest

# Frontend tests
cd frontend && npm run test
```

## Deployment

See `/docs/deployment/` for production deployment guides.
