# Section 09 / Batch B — UI States and Accessibility Fix

Date: 23 October 2026

## Assessment

**PASS for the implemented Batch B code and deterministic frontend checks. Authenticated browser and assistive-technology verification remains pending.**

This pass is limited to the UI-state and interaction gaps confirmed in `VISUAL_CONSISTENCY_AUDIT.md`. It does not change page layouts, workflow eligibility, publication authorization, or GitHub write behavior.

## Confirmed defects

- API failures were reduced to a few generic strings. Browser offline, transport failure, timeout, authentication expiry, authorization failure, billing failure and domain validation were not represented by one typed contract.
- React Query retried every failed read once, including permanent authorization and validation failures. Mutation retry behavior was implicit.
- Expired authentication cleared account state and redirected to login without preserving a safe explanation.
- The mobile navigation moved focus into the drawer but did not trap focus or consistently restore it.
- The account menu lacked Escape, arrow, Home and End behavior.
- Repository Settings tabs lacked roving focus and arrow-key navigation.
- The final publication write could be activated from the inline form without a keyboard-safe final dialog, although backend approval checks remained in place.
- Branch and patch clipboard operations did not consistently announce success after completion or announce failure.
- Manual notification and profile refreshes did not announce successful completion.
- Reduced-motion coverage existed in individual files but did not cover all shared transitions and animations.

## Corrections implemented

### Error, retry and session state

- Added `classifyApiError`, which returns a typed kind, safe message, status and retryability for offline, network, timeout, 401, 403, 402, rate-limit, server, domain and unknown failures.
- Preserved saved backend/provider messages for HTTP 402 and other domain failures. Workflow/agent failures therefore retain their useful saved explanation.
- Restricted automatic query retry to one transient network, timeout, rate-limit or server retry. Offline, authentication, permission, billing and validation failures are not automatically retried.
- Explicitly disabled automatic mutation retries to avoid duplicate workflow and publication operations.
- Stored only the fixed session-expired notice in session storage before clearing account-scoped stores and the query cache. Login consumes the notice once and displays: “Your session expired. Please sign in again.”
- Browser-storage failure cannot prevent authentication cleanup or redirect.

### Feedback and focus behavior

- Standardized the permission-denied text through the shared classifier.
- Added post-resolution live-region feedback for branch-name and unified-patch copy actions.
- Added completion announcements for manual Notifications refresh, mark-all-read and Profile analytics refresh. Existing error regions remain responsible for failed operations.
- Added mobile drawer Tab trapping, Escape close and opener focus restoration.
- Added account-menu opening focus, Escape restoration and wrapped Arrow/Home/End navigation.
- Added roving `tabIndex`, Arrow/Home/End navigation and ARIA tab/panel relationships to Repository Settings tabs.
- Added a keyboard-safe final publication confirmation dialog. It traps focus, closes with Escape, restores focus and rechecks the existing publication state before invoking the existing publish mutation. The typed `PUBLISH`, exact approval digest and backend safety gates remain unchanged.
- Added a shared visible `:focus-visible` outline.

### Motion

- Added a global `prefers-reduced-motion: reduce` fallback that removes smooth scrolling and reduces animation and transition duration while preserving component state changes.

## Files modified for Batch B

- `frontend/src/api/errorMessage.ts`
- `frontend/src/api/errorMessage.test.mjs`
- `frontend/src/app/queryClient.ts`
- `frontend/src/components/AppHeader.tsx`
- `frontend/src/features/application/pages/NotificationsPage.tsx`
- `frontend/src/features/application/pages/ProfilePage.tsx`
- `frontend/src/features/application/pages/SettingsPage.tsx`
- `frontend/src/features/auth/api/authenticatedClient.ts`
- `frontend/src/features/auth/pages/LoginPage.tsx`
- `frontend/src/features/auth/styles/login.css`
- `frontend/src/features/auth/utils/sessionNotice.ts`
- `frontend/src/features/auth/utils/sessionNotice.test.mjs`
- `frontend/src/features/issues/utils/aiError.ts`
- `frontend/src/features/onboarding/components/ConfirmDialog.tsx`
- `frontend/src/features/repositories/pages/RepositoryDetailsPage.tsx`
- `frontend/src/features/repositories/styles/repositories.css`
- `frontend/src/features/workflow/components/PublicationPanel.tsx`
- `frontend/src/features/workflow/components/WorkflowCodeReview.tsx`
- `frontend/src/layouts/AppLayout.tsx`
- `frontend/src/styles/globals.css`
- `frontend/src/utils/actionFeedback.ts`
- `frontend/src/utils/actionFeedback.test.mjs`
- `frontend/src/utils/keyboard.ts`
- `frontend/src/utils/keyboard.test.mjs`
- `frontend/src/utils/accessibilityIntegration.test.mjs`

Pre-existing Section 08/sidebar and Section 09 Batch A working-tree changes were preserved and are outside this file list.

## Verification

- Focused state/accessibility tests: **10 passed**.
- Full frontend Node test suite: **110 passed, 0 failed**.
- `npm.cmd run build`: **passed**. Vite retained its existing large-chunk advisory; it is not a Batch B failure.
- `npm.cmd run lint`: **passed**.
- `git diff --check`: **passed**; Git emitted only existing LF-to-CRLF working-tree notices.
- No Gemini request, GitHub write, database migration, publication, commit, push or deployment was performed.

The deterministic tests cover failure classification (including 402 preservation), bounded safe query retry, one-time session notice handling, delayed clipboard success/failure, roving keyboard navigation, focus wrapping, reduced-motion declarations and the publication dialog wiring.

## Remaining limitations

- Authenticated browser verification is still required for a real expired-token redirect, mobile drawer focus order at 390 px, account menu behavior with a screen reader, and focus restoration after an actual publication-dialog cancel.
- OS/browser reduced-motion behavior and live-region pronunciation should be checked with the target browser and assistive technology. Automated checks verify the contract and wiring, not spoken output.
- The final publication button was not exercised against GitHub. The repair intentionally stops before any external write.
