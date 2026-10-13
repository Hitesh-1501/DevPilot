# Section 03 configuration audit

## Existing contract

| Setting | Stored in | API | Runtime behavior | Section 03 decision |
| --- | --- | --- | --- | --- |
| Configured branch | `project_configurations.configured_branch` | Configuration read, validate, and save endpoints | GitHub validation confirms the branch exists in the authenticated account's repository. | Retained as the only editable onboarding setting. |
| AI analysis enabled | `project_configurations.ai_analysis_enabled` | Configuration read and save endpoints | Persisted and returned, but current analysis and workflow services do not enforce it. | Removed from onboarding controls. Existing values remain compatible; new records use `false`. |
| Automatic issue analysis enabled | `project_configurations.automatic_issue_analysis_enabled` | Configuration read and save endpoints | No webhook, scheduler, or synchronization service consumes it to start analysis. | Removed from onboarding controls. Existing values remain compatible; new records use `false`. |
| Draft pull requests enabled | `project_configurations.draft_pull_requests_enabled` | Configuration endpoints; validation conditionally requires push | Persisted and validated when true, but publication does not consume it as a preference. | Removed from onboarding controls. Existing values remain compatible; new records use `false`. |
| Workflow notifications enabled | `project_configurations.workflow_notifications_enabled` | Configuration read and save endpoints | `NotificationService.emit` checks the selected repository configuration before persisting plan, task, workflow, validation, and publication events. | Implemented as a real toggle with a backward-compatible `true` default. |

The compatibility fields remain in the frontend request, Pydantic schema, SQLAlchemy model, and database table. Section 03 does not alter historical rows.

## Permissions and ownership

The backend derives all five displayed capabilities from the live repository permission response. Read repository content, issues, pull requests, and branches are required to continue. Push capability is displayed as publication availability; it does not imply that publication is approved. No UI control can grant GitHub access.

Repository ownership is enforced by comparing the repository's `github_account_id` with the authenticated user's GitHub account before permissions, branch validation, configuration reads, or writes.

## Completion behavior

Previously, a successful save showed a progress overlay, automatically navigated to `/onboarding/ready`, and then automatically navigated to Dashboard. Section 03 keeps the progress state while the API is pending and shows one success dialog only after confirmed persistence. It offers Dashboard and the configured repository as real destinations.

`/onboarding/ready` remains for route compatibility. It requires completed in-browser onboarding state, displays the real selected repository, offers explicit destinations, and retains its timed Dashboard transition.

## Target-only candidates

- **Workflow Notifications:** implemented with migration `a8b9c0d1e2f3`; every repository-scoped notification emission supplies its repository ID and central enforcement suppresses new events when disabled.
- **Save Analysis History:** omitted because analysis, plan, approval, testing, review, and publication records are required for authorization, recovery, and auditability.

No database migration or backend contract change is required.
