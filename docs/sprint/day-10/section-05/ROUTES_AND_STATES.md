# Section 05 routes and persisted states

All paths below are protected by the existing React `ProtectedRoute`. The FastAPI issue routes also check the authenticated user, repository ownership, and issue association. Query parameters select saved records and views; they do not authorize actions.

| Journey | Frontend route | API / state |
| --- | --- | --- |
| Issue detail | `/issues/:repositoryId/:issueNumber` | `GET /github/repositories/:repositoryId/issues/:issueNumber` |
| AI Analysis | `/issues/:repositoryId/:issueNumber/analysis` | `GET .../analyses`; `POST .../analyze` creates a saved run |
| Saved analysis | Same path with `?analysis=:analysisId` | ID is resolved only from the owned issue's analysis history |
| Engineering Plan | `/issues/:repositoryId/:issueNumber/engineering-plan` | `GET .../engineering-plans`; `POST .../engineering-plan` creates a plan from a completed analysis |
| Saved plan | Same path with `?plan=:planId` | ID is resolved only from the owned issue's plan history |
| Task Breakdown | Plan path with `?plan=:planId&view=tasks` | Displays saved ordered tasks and dependencies; no duplicate data model |
| Dependencies / Testing / Implementation | Plan path with `view=dependencies`, `view=testing`, or `view=implementation` | Read-only projections of the saved plan |
| Plan Review | Plan path with `view=review` | `POST .../engineering-plan/:planId/approve` or `.../reject` only when latest completed analysis and plan match and review details exist |
| Plan Approved | Plan path with `view=approved` | Displays only a saved `approval_status=approved` plan; re-reads plan history after approval |
| AI Workflow | `/issues/:repositoryId/:issueNumber/workflow` | Opens only on an explicit click. Workflow start and publication keep their existing separate gates. |

The `analysis` query is kept for direct entry to plan generation; opening that URL alone never creates a plan. The AI Analysis “Generate Engineering Plan” button calls the existing POST and navigates to the saved plan ID only after the response. Refresh, back/forward and deep links retrieve persisted records. Unknown or cross-issue IDs show an unavailable state instead of silently switching to a different record.

Analysis states are empty, request in progress, saved pending/in-progress, saved completed, saved failed, and transport/API error. Plan states are empty, generating, saved pending/in-progress, saved failed, completed awaiting approval, approved, and rejected. Historical and stale plans remain readable but cannot be approved, rejected, or opened for execution. The backend is still the final authority for every mutation.

Backward compatibility: historical plans may have no `review_details`, effort, risk, file candidates, or analysis confidence. The UI says “Not recorded” for those fields. AI file suggestions are never presented as repository-verified paths. No migration or backend schema change was needed.
