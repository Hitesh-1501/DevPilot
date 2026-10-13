# Day 10 Section 03 — Repository onboarding

## References inspected

All five images in `03_Repository_Onboarding/current_design/`, the approved `target_screens/onboarding_screens.png`, and `DESIGN_NOTES.md` were inspected visually at original resolution.

## Screens redesigned

- Shared compact shell, branding header, and four-step progress indicator.
- GitHub Connected uses `/auth/me` for the real username, email, and avatar. Its OAuth explanation no longer overstates repository-level access limits.
- Repository Selection uses a compact searchable single-selection list with owner/name, description, visibility, language, selected state, count, loading, empty, error, and long-name handling.
- Repository Permissions shows backend capability results. Four read capabilities are required; publication capability is reported separately and never treated as approval.
- Project Configuration retains the validated branch selector, adds one enforced Workflow Notifications preference, and presents mandatory approval and history safeguards as non-toggle system protections.
- Ready remains compatible and shows the selected repository with explicit destinations.

## Configuration decisions

Configured branch and Workflow Notifications are editable. Workflow Notifications is persisted per repository and centrally suppresses new plan, coding-task, validation, workflow, and publication notifications when disabled. Existing configurations default to enabled through migration `a8b9c0d1e2f3`.

AI Analysis, Automatic Issue Analysis, and Draft Pull Requests remain removed from onboarding because the current runtime does not enforce those persisted values. Their API/database fields remain compatible with historical configurations; safe `false` defaults apply to new onboarding records.

Save Analysis History was omitted because those records are required for approval, audit, and recovery. See `CONFIGURATION_AUDIT.md`.

## Backend and migrations

Added `project_configurations.workflow_notifications_enabled` with a non-destructive, backward-compatible `true` default. Configuration schemas and services read and save it. All repository-scoped notification call sites pass the repository ID, and `NotificationService` enforces the preference before persistence. No dependency changed.

## Completion dialog and navigation

`Save & Continue` validates and saves through the existing APIs. Failure preserves the form and displays the API error. Success opens an accessible `Repository is ready` dialog with the real repository and branch. Focus moves into the dialog, Tab is trapped, Escape follows the safe Dashboard destination, and actions go to Dashboard or repository details.

Normal repository navigation remains independent of onboarding.

## Responsiveness

Styles include desktop, 768px, and 440px/390px adaptations for the stepper, repository metadata, permission and settings rows, narrow-screen actions, dialogs, long names, and overflow containment.

Desktop rendering was verified against a deterministic local-only API fixture. The fixture performed no GitHub or development-database mutation. Updated evidence:

- [Project Configuration](visuals/project-configuration.png)
- [Repository Selection](visuals/repository-selection.png)

## Verification

- Focused backend configuration, notification enforcement, validation, ownership/profile, service, and persistence tests: **13 passed**, 7 dependency deprecation warnings.
- Frontend ESLint: **passed**.
- TypeScript and production build: **passed**, 2,042 modules transformed; existing Vite large-chunk advisory remains.
- Repository single-select browser behavior: **verified**; selecting a second row left exactly one selected option.
- Confirmed-save success dialog: **verified with deterministic APIs**; it appeared after validation/save returned and displayed the exact repository and branch.
- Live GitHub writes: **none**.

## Limitations and approval

- Browser screenshots and save confirmation use deterministic local APIs; they do not prove live GitHub availability.
- Compatibility fields remain in the contract although three are no longer exposed as onboarding preferences.
- No Section 04 work started.

Section 03 is implemented and awaits authenticated screenshot review.
