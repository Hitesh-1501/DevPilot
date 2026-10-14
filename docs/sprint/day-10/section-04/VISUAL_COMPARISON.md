# Day 10 Section 04 — Visual comparison

All six approved PNGs in `04_Repositories_Issues/target_screens` were opened and inspected before implementation. Screenshots define presentation; APIs and persisted records define content and actions.

| Route | Component and data source | Target | Implemented restructuring | Preserved behavior |
| --- | --- | --- | --- | --- |
| `/repositories` | `RepositoriesPage`; repository list/sync APIs | `repository_screen.png` | Identity header, prominent search, full-width metadata rows, visibility, detail and GitHub actions | Server search/pagination, sync, retry and empty states. No invented sort/view controls. |
| `/repositories/:repositoryId` | `RepositoryDetailsPage`; repository detail API | `repository_detail_screen.png` | Shared identity/tabs, overview metadata and access panel | Returned owner, visibility, language and branch only. Supported issue navigation; no health score, activity, sync date, or repository-wide analysis. |
| `/repositories/:repositoryId/branches` | `RepositoryDetailsPage`; branch API | `repository_branches screen.png` | Searchable read-only rows with commit prefix, default badge and external link | Search over fetched branches. `protected: true` is verified; false/missing is “Protection not reported,” never proof of no protection. |
| `/repositories/:repositoryId/settings` | `RepositoryDetailsPage`; configuration read/validate/save APIs | `repository_settings_screen.png` | Source control, enforced automation preference, safety protections, reset and confirmed save | Branch and Workflow Notifications are editable. Historical analysis/automatic-analysis/draft-PR values remain preserved but are not exposed as functional toggles because runtime enforcement is incomplete. |
| `/issues` | `IssuesListPage`; account issue API | `repository_issue_screen.png`, adapted globally | GitHub Issues identity, sync, repository/status/priority/search toolbar and table | Account-wide filters, pagination, sync, navigation and Analyze action. |
| `/repositories/:repositoryId/issues` | `IssuesListPage`; repository issue API | `repository_issue_screen.png` | Shared repository identity/tabs plus scoped issue heading and toolbar | Fixed repository context, scoped sync and pagination; no redundant repository selector. |
| `/issues/:repositoryId/:issueNumber` | `IssueDetailPage`; issue/repository/comments APIs | `issue_detail_screen.png` | Large issue identity/actions, two-column description/discussion/information layout | Safe Markdown structure preserves actual headings, lists, task-checkbox state, inline code and links. Comments, retry, AI navigation and GitHub links remain. |

Shared additions are `RepositoryChrome` for repository identity/tabs and `IssueMarkdown` for safe issue/comment presentation. Existing theme tokens, shell, badges, async states and pagination remain authoritative.

Repository language/visibility/update filters were omitted because the current paginated API cannot apply them truthfully across the full authorized collection. Decorative view controls and unsupported branch actions were also omitted.
