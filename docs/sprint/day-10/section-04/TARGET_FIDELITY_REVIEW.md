# Section 04.2 target-fidelity review

The approved images in `04_Repositories_Issues/target_screens` were compared with the rendered Section 04 routes. DevPilot theme tokens and verified application data remain authoritative.

| Screen | Previous structure and mismatch | Corrected structure | Deliberately omitted |
| --- | --- | --- | --- |
| Repositories | A constrained, plain list left large unused space; metadata and actions competed within each row. | Full workspace composition, larger identity header, working search/visibility/language toolbar, separated repository cards, deterministic accent variation, GitHub update time, stronger icon/name/visibility hierarchy, metadata column and aligned GitHub action. | Missing GitHub descriptions and update sorting remain unavailable until supported by persisted data. |
| Repository Overview | Two sparse panels with little visual balance. | Larger repository identity and tabs, grouped verified metadata, paired issue/settings actions, a three-row repository-health panel, and a real synchronized recent-issue section. | Health scores, code-analysis readiness and last-sync claims without verified sources. |
| Branches | Compact rows under a small header. | Larger section header, working search/protection/name-sort controls, taller branch rows, SHA prefix, default status, conservative protection status, GitHub link and copy action. | Branch author/time and mutation/menu controls. |
| Repository Settings | Only the working notification preference appeared, making the target's AI section look incomplete. | Compact Source Control, AI & Automation, and Safety & Security groups. All four saved preferences are represented; only workflow notifications is editable. The other three show their saved value and `Not enforced`. Required approval/history have distinct mandatory badges. | Editable toggles for preferences whose runtime behavior is not implemented. |
| Global Issues | Header action was separated with negative positioning; table and toolbar felt undersized. | Unified identity/action header, balanced four-control toolbar, stronger table header, taller rows, aligned Analyze action and footer. | Grid mode and fabricated priority values. |
| Repository Issues | The issue tools previously appeared outside the normal repository navigation flow. | Repository identity and tabs remain visible, with the repository-scoped issue controls and table rendered directly below the active Issues tab. | Global repository selector in a fixed repository context and decorative grid mode. |
| Issue Detail | Content and sidebar were narrow, with a plain empty discussion message. | Wider two-column reading layout, larger description surface, safe Markdown typography, polished discussion empty state and consistently spaced metadata rows. | In-app edit/comment controls because the authorized write APIs are not implemented. The Edit link continues to GitHub. |

## Implementation notes

- `RepositoryChrome` continues to centralize repository identity and tab navigation.
- Repository visibility and language filters were added to the existing database-backed list API, including account-scoped repository queries. They use persisted GitHub metadata and do not call GitHub while filtering.
- A Section 04 stylesheet is imported after shared product rules. It removes the unintended `1280px` cap only from repository and issue routes, adds the reference's subtle navy depth, and leaves Sections 01–03 unchanged.
- Responsive layouts collapse filters and detail grids while retaining actions and horizontal table containment.

## Remaining visual checks

The authenticated in-app browser rendered the corrected repository list at its fixed narrow/tablet viewport. The card hierarchy, functional filters and responsive layout were verified there. The available browser surface cannot produce the required true desktop and 390 px captures, so exact desktop spacing and phone screenshots remain for user review; no claim of visual approval is made.
