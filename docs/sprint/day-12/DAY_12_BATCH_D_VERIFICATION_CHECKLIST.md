# Day 12 Batch D — Manual Verification Checklist

Use an authenticated local DevPilot session backed by safe deterministic fixtures. Do not trigger live AI, GitHub publication, or development/production database mutations.

## Setup

1. Start the frontend/backend using the project's approved local test configuration.
2. Open browser developer tools and the Accessibility tree.
3. Test at 1440, 1024, 768, and 390 CSS pixels at 100% zoom.
4. Repeat keyboard checks with reduced motion enabled.

## Repository Access

1. Open `/onboarding/repository-access` with multiple fixture repositories, including a long `owner/repository-name`.
2. Confirm the group is announced as “Repositories” with single-select radio choices and the usage instruction.
3. Tab from Search into the group. Confirm only the current/selected radio is the group's Tab stop.
4. Use ArrowDown/ArrowUp (and platform-supported directional keys) to move/select. Confirm visible focus and selected text agree with the store-backed choice.
5. Press Space on a choice; click and tap another choice. Confirm one selection only.
6. Type a filter that retains the focused choice, then one that removes it. Confirm focus remains predictable and Search stays usable.
7. Confirm focus/Arrow movement causes no repository sync request. Click Sync GitHub once and confirm exactly one guarded request.
8. Check loading, no repositories, no matches, API failure/retry, sync failure, and selected states.
9. Confirm no page-level horizontal overflow and practical touch targets at every viewport.

## Reports

1. Open `/reports` and inspect each sortable `<th>` in the accessibility tree.
2. Confirm exactly one active header has `aria-sort`; inactive sortable headers do not claim an active direction.
3. Activate Issue/repository, Workflow status, Started, and Updated with Enter and Space.
4. For each key, confirm first activation requests ascending order and second activation requests descending order, with one URL/history entry per activation.
5. While the request is pending, confirm sort controls are disabled and duplicate requests are not issued.
6. Use Back, Forward, reload, pagination, and a Report detail return link. Confirm URL, visual icon, announced sort direction, rows, and mobile presentation agree.
7. Check loaded, filtered empty, initial loading, retained-data refresh, failure/retry, timeout, and session-expired states.
8. Confirm the table is internally scrollable where needed and the document does not overflow at each viewport.

## Notifications

1. Open `/notifications` and confirm one named `tablist`, five stable tabs, and exactly one `aria-selected="true"` tab with `tabindex="0"`.
2. Confirm every tab controls `notification-feed-panel`, which is one `tabpanel` labelled by the currently selected tab.
3. Use ArrowLeft/ArrowRight, Home, and End. Confirm focus and selection move together without duplicate notification requests.
4. Press Tab from the selected tab and confirm focus enters the panel predictably; Shift+Tab returns to the selected tab path.
5. Click/tap each tab and use the Category select. Confirm the same active category and panel label are represented.
6. While data refreshes, confirm tab focus/selection remains stable.
7. Check zero notifications, filtered empty, one/many records, loading, retained-data refresh, failure/retry, unread mutation, Mark all read, timeout, and session expiry.
8. At 390 px, confirm the tab strip scrolls without clipping focus and no page-level horizontal scrollbar appears.

## Evidence to record

- Browser/version and assistive technology used.
- Viewport screenshots for all three screens at 1440, 1024, 768, and 390 px.
- Accessibility-tree screenshots for selected radio, active sorted header, selected tab, and labelled tabpanel.
- Network log confirming no request on repository focus movement and one request per sort/tab data transition.
- Any browser-specific radio-key behavior or focus fallback difference.

Only after these checks pass should D12-A-007 and D12-A-008 move from **IMPLEMENTED — VERIFICATION PENDING** to **RESOLVED**.
