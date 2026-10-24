# Section 06 navigation and states

## Navigation rules

- The selected run, view, task and proposed file live in the URL so refresh and browser history restore the same inspection context.
- The latest persisted active state is automatic only while no explicit `view` is present.
- Clicking a stage records no application data and calls no agent.
- **Return to Current Stage** resumes automatic state selection without changing the workflow.
- Historical runs remain selectable and cannot be confused with the current issue route because repository and issue ownership are checked in the page and API.

## Visible states

| Screen | Source of displayed data | Actions |
| --- | --- | --- |
| Workflow Overview | Saved run, tasks, status and current task | Open a read-only stage. |
| Coordinator Execution | Saved task order, dependencies and agent fields | Open a task. |
| Task Breakdown | Saved runtime task objects | Open the selected task in Coding Agent view. |
| Coding Agent Execution | Saved task scope, dependency state, branch metadata and mutation pending state | Execute only when backend prerequisites are visibly satisfied; backend rechecks all gates. |
| Code Changes | Saved validated `code_change` proposals | Select a proposed file for diff review. |
| Code Diff Viewer | Saved patch/new content for one exact task and file | Switch among persisted proposed files. |
| Coding Stage Completed | Completed coding run and saved proposal count | Inspect changes/diffs or explicitly continue to post-coding review. |
| Workflow Action Failed | Saved failed task/stage/run, safe errors and failed events | Retry the failed task or start a new retry run when supported. |

## Truthful progress

The provider does not expose a measurable percentage or token-level live stream through the current workflow contract. While a Coding Agent request is pending, the UI uses an indeterminate spinner and says it is waiting for a validated proposal. The activity rail displays persisted `WorkflowEvent` records only. It never fabricates logs, percentages, elapsed-time estimates, test passes or completion.

## Responsive and accessibility behavior

- Desktop uses a stage rail, central selected view and sticky activity rail.
- At intermediate widths the activity rail moves below the main workspace.
- At mobile widths the stage rail becomes a horizontally scrollable view selector and dense rows stack.
- Buttons retain native keyboard behavior, focus styling comes from the shared product UI, status is expressed by text as well as color, and reduced-motion disables the spinner animation.

