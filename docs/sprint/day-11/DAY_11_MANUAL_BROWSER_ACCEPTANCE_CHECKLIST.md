# DevPilot Day 11 — Manual Browser Acceptance Checklist

Use this checklist to close the rendered evidence gaps recorded in `DAY_11_FINAL_UI_MOTION_ACCEPTANCE_AUDIT.md`. It intentionally avoids live AI calls, GitHub writes, publication, database changes and fabricated fixtures.

## 1. Start the documented local application

Prerequisites:

- Use the existing local backend/database/Redis configuration and an already authorized development account.
- Do not paste or record OAuth tokens, API keys, cookies or private repository content.
- Use existing saved issues, plans and workflow runs for read-only stage inspection.

Frontend:

```powershell
cd "D:\web projects\DevPilot\frontend"
npm.cmd install
npm.cmd run dev
```

Start the FastAPI backend with the repository's existing documented local configuration. Do not run the backend test fixture against development data and do not enable live Gemini/GitHub mutations for this visual pass.

Open `http://localhost:5173` and authenticate normally if no authorized session already exists. Never bypass GitHub OAuth.

## 2. Capture matrix

For each representative route, capture at exactly 1440, 1024, 768 and 390 CSS pixels. Record browser zoom, device-pixel ratio, route, run/task identity and whether the content is live saved data or a deterministic local fixture.

- Public: `/`, `/login`
- Onboarding: configuration, repository access, repository permissions, project configuration and ready (only with a safe existing onboarding/test account)
- `/dashboard`
- `/repositories` and one authorized saved repository detail
- `/issues` and one saved issue detail
- Saved AI Analysis and Engineering Plan routes; do not click Run/Regenerate
- `/issues/{repositoryId}/{issueNumber}/workflow` plus one exact saved `runId`
- Saved Coding/Code Changes, Impact, Testing, Review, Documentation and Publication views; navigation only
- `/reports` and one saved `/reports/{runId}`
- `/profile`
- `/notifications`
- `/settings`

At each width verify:

- no page-level horizontal overflow;
- important content is not clipped;
- tables switch to supported cards/scroll containers;
- long filenames and unified diff lines scroll internally;
- Activity History scrolls independently;
- charts/heatmaps retain readable labels or documented compact behavior;
- dialogs remain within the viewport;
- touch targets and mobile navigation remain reachable.

## 3. Truthful state and motion walkthrough

Use saved/deterministic states only.

- Confirm Landing section reveals occur once on entry and do not block content.
- Confirm Login becomes busy immediately and cannot be invoked twice. Do not complete a second live OAuth flow merely for animation evidence.
- Confirm onboarding step completion follows saved data rather than the current route.
- Observe Analysis/Plan skeleton and working components only with an approved deterministic request fixture; never incur a provider call.
- In a saved running workflow, confirm only the actual current stage pulses.
- Select an older stage and confirm `Viewing` is distinct from the actual current stage and no agent starts.
- Reload a completed run and confirm completed stages do not replay as newly completed.
- Confirm blocked, failed and cancelled stages do not use running motion.
- Confirm Testing `Not run` is never green/passed and shows no invented test totals.
- Confirm permanent Review/provider errors expose only safe manual recovery.
- Confirm Publication approval, exact `PUBLISH` confirmation and outcome reconciliation are keyboard usable, but do not submit publication.
- Switch Code Changes files and confirm exact diff content remains stable without per-line animation.

## 4. Keyboard and focus

Without a pointer:

1. Tab through sidebar/header controls and confirm a visible focus ring.
2. Open the account menu; use arrows/Tab as supported, press Escape, and confirm focus returns to the profile trigger.
3. At mobile width, open the navigation drawer, Tab/Shift+Tab across both boundaries, press Escape and confirm focus returns to the menu button.
4. Confirm body scrolling is locked while the drawer/dialog is open and restored afterward.
5. Use Left/Right/Home/End on Settings and Notification tabs where supported.
6. Open (but do not submit) the Publication confirmation dialog; verify initial focus, tab trapping, Escape cancellation and trigger focus restoration.
7. With a screen reader or accessibility inspector, verify busy/status/error announcements occur once and decorative skeletons are not noisy.

## 5. Reduced motion

In browser developer tools emulate `prefers-reduced-motion: reduce`, then reload each representative screen.

- Content must render immediately without entrance delay.
- Decorative pulses, shimmer, connector and chart-draw animation must stop.
- Loading, running, success, failure, blocked and cancelled meanings must remain visible through text/icons, not color or motion alone.
- Controls, dialogs and navigation must remain usable.

Restore the normal preference and confirm motion is subtle, bounded and does not replay on unrelated rerenders.

## 6. Network and recovery states

Use browser developer tools only with read operations unless a deterministic local fixture explicitly supports a safe mutation.

- Offline: confirm an offline/connectivity message and safe retry.
- Throttled/timeout fixture: confirm timeout is distinct from offline.
- Existing deterministic 401/403 fixtures: verify session-expired and permission-denied copy without exposing response bodies.
- Existing deterministic HTTP 402 fixture: confirm billing/provider detail is preserved and no automatic retry occurs.
- Refresh a loaded list while forcing a read failure and confirm cached content remains visible where supported.
- Do not retry workflow/publication mutations by network replay or repeated clicking.

## 7. Evidence record

For each capture record:

- route and exact saved run/task/stage identity;
- viewport and zoom;
- live saved data versus deterministic fixture;
- loading/empty/running/success/failure state shown;
- keyboard/reduced-motion result;
- screenshot or short recording path;
- any overflow, layout shift, repeated animation or inaccessible control.

Do not mark Day 11 `FULLY VERIFIED` until all four target widths, representative motion states, keyboard focus, reduced motion and the saved workflow/post-change flow pass this checklist.
