# API Documentation

## Base URL
`http://localhost:8000/api`

## Authentication
All endpoints require a valid GitHub OAuth token in the Authorization header.

```
Authorization: Bearer <github_token>
```

## Endpoints

### Repositories
- `GET /repositories` - List user repositories
- `GET /repositories/{id}` - Get repository details
- `GET /repositories/{id}/issues` - Get issues for repository
- `GET /repositories/{id}/engineering-plan` - Get AI-generated engineering plan

### Issues
- `GET /issues` - List all issues across repositories
- `GET /issues/{id}` - Get issue details
- `POST /issues/{id}/analyze` - Analyze issue with AI

### Engineering Plan
- `GET /engineering-plan` - List all engineering plans
- `GET /engineering-plan/{id}` - Get specific plan

### Reports
- `GET /reports` - List all reports
- `GET /reports/{id}` - Get report details

## Error Handling

All errors follow this format:

```json
{
  "detail": "Error message",
  "status": 400,
  "type": "validation_error"
}
```
