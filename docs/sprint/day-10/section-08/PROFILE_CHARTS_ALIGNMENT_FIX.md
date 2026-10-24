# Profile Charts Alignment Fix

## Scope

This pass is limited to the Profile screen's **Contribution Activity** and **Repository Activity** panels. The visual reference was `DevPilotAI_resouces/08_Supporting_Screens/target_screens/profile_screen.png`.

## Problems found

- The period labels looked like controls but were static spans.
- Contribution and repository charts used different content heights, and the repository metadata note added an unnecessary block below the chart.
- Repository activity stacked unlike event types in one bar, which made category comparisons difficult and did not match the reference.
- The activity chart had grid lines but no numeric axis, sparse date labelling, and did not use the full plot width clearly.
- Loading was rendered through the same unavailable state as a real fetch failure.
- Mobile headers did not give the chart range control enough width.

## Changes

### Range controls

- Added native, labelled select controls to both chart headers.
- Contribution Activity supports 3, 6, and 12 months by filtering the saved 12-month contribution payload in the browser.
- Repository Activity supports 7 and 30 days by filtering the saved 30-day payload. A 90-day option is intentionally absent because the current backend response does not contain 90 days of evidence.
- Changing a range does not trigger GitHub or Gemini requests.

### Contribution Activity

- Kept the backend-provided contribution levels and dates as the only source of heatmap cells.
- Made month labels, weekday labels, cell density, total, and Less/More legend share a compact chart area.
- The displayed total is recalculated from the selected saved range.
- Preserved horizontal keyboard scrolling for long ranges.

### Repository Activity

- Replaced stacked columns with grouped Commits, Pull requests, and Issues bars.
- Added numeric y-axis labels, horizontal grid lines, evenly distributed date labels, a data-driven legend, and full-width plotting.
- Categories with no values in the selected range are omitted from the legend and bar groups.
- A real zero-event range displays an inline empty message rather than pretending that data retrieval failed.
- Removed the success-state metadata/info row beneath the SVG. Its content duplicated the panel subtitle and was the source of the oversized trailing block reported in the UI.

### States and responsive layout

- Loading, success, and unavailable/error presentations are mutually exclusive.
- Added chart-specific loading skeletons instead of showing an unavailable warning while the request is in progress.
- Both cards use the same flex structure and minimum height on desktop.
- At 850px and below the panels stack. At 600px and 390px the headers wrap, the selects use the available width, and the charts remain horizontally scrollable without clipping filenames or page content.

## Files changed for this pass

- `frontend/src/features/application/pages/ProfilePage.tsx`
- `frontend/src/features/application/styles/application.css`
- `frontend/src/features/application/utils/profilePresentation.ts`
- `frontend/src/features/application/utils/profilePresentation.test.mjs`
- `docs/sprint/day-10/section-08/PROFILE_CHARTS_ALIGNMENT_FIX.md`

No backend contract or dependency changed in this pass.

## Verification

| Check | Result |
| --- | --- |
| Frontend presentation tests (`node --test` over every `*.test.mjs` under `frontend/src`) | PASS — 95 tests |
| `npm.cmd run lint` | PASS |
| `npm.cmd run build` | PASS |
| Production bundle | PASS — Vite emitted the existing chunk-size advisory only |
| `git diff --check` | PASS (line-ending conversion warnings only) |

Range tests cover contribution and activity filtering using deterministic saved payloads. The existing presentation suite also verifies identity, metrics, date labels, chart scaling, navigation safety, workflow states, and diff presentation.

## Visual evidence and limitation

The target image was inspected directly. A local Vite server started successfully at `127.0.0.1:5173`, but the available in-app browser could not reach the local server and returned `ERR_CONNECTION_TIMED_OUT`. Therefore no new 1440px, 1024px, 768px, or mobile screenshots are claimed. Visual acceptance in an authenticated browser remains pending; build success is not treated as screenshot verification.
