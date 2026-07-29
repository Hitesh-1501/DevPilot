# Database Schema

## Tables

### users
- `id` (UUID, Primary Key)
- `github_id` (String, Unique)
- `username` (String)
- `email` (String)
- `avatar_url` (String)
- `created_at` (Timestamp)

### repositories
- `id` (UUID, Primary Key)
- `github_id` (String)
- `user_id` (Foreign Key)
- `name` (String)
- `url` (String)
- `description` (Text)
- `language` (String)
- `stars` (Integer)
- `created_at` (Timestamp)

### issues
- `id` (UUID, Primary Key)
- `github_id` (String)
- `repository_id` (Foreign Key)
- `title` (String)
- `body` (Text)
- `status` (Enum: open, closed)
- `created_at` (Timestamp)

### engineering_plans
- `id` (UUID, Primary Key)
- `repository_id` (Foreign Key)
- `content` (JSON)
- `created_at` (Timestamp)

### reports
- `id` (UUID, Primary Key)
- `repository_id` (Foreign Key)
- `type` (String)
- `content` (JSON)
- `created_at` (Timestamp)
