# Final UI Regression Hotfix Acceptance Matrix

| Requirement | Evidence | Verdict |
|---|---|---|
| Dashboard metric layout is styled on direct first load | Shared metric contract moved to eagerly loaded `product-ui.css`; focused regression passes | PASS (automated) |
| Dashboard SVG wave cannot expand into a black page artifact | Explicit absolute bounds, transparent SVG background, `fill:none`, constrained path | PASS (automated) |
| Hard refresh and internal navigation use the same CSS ownership | Dashboard no longer depends on lazy `application.css` | PASS (automated), browser pending |
| Protected shell remains mounted between application routes | Nested `ProtectedAppShell` + `Outlet`; focused source contract passes | PASS (automated) |
| Routine route chunks do not replace the full shell | Inner `Suspense` uses `route-loading--page` | PASS (automated) |
| Initial protected entry still validates the session | Existing `ProtectedConnectivityGate` remains outside the nested outlet | PASS |
| Real reconnection still revalidates `/auth/me` | Existing online/offline probe, session version and active-query invalidation preserved | PASS |
| Mutations are not replayed on recovery | Existing query-client mutation retry policy unchanged | PASS |
| Knowledge empty/error/timeout actions are consistently styled | Route-owned `knowledge-action` rules and responsive/focus/reduced-motion coverage | PASS (automated) |
| Knowledge records and policy behavior remain truthful | No data/API/state or private-policy logic changed | PASS |
| Full frontend regression suite | 201 passed, 0 failed, 0 skipped | PASS |
| Production build and ESLint | Both completed successfully | PASS |
| Direct Chrome hard refresh at `/dashboard` | In-chat browser returned `ERR_CONNECTION_TIMED_OUT` | BLOCKED |
| Repeated authenticated route navigation | Browser transport unavailable | BLOCKED |
| Responsive 1440/1024/768/390 screenshots | Browser transport unavailable | BLOCKED |
| Live offline/session-expiry rendering | Safe browser session unavailable | BLOCKED |

## Final classification

The reproduced implementation defects are fixed and regression-covered. Final
visual acceptance is **PARTIAL** until a reachable authenticated browser completes
the blocked rows without overlap, unstyled flashes, global connection overlays,
or horizontal overflow.
