# Final Batch D3 Performance Acceptance Matrix

| Area | Before / observation | Correction or evidence | Result |
|---|---|---|---|
| Initial JavaScript | 807.64 kB, gzip 221.98 kB, Vite warning | Lazy route chunks: 353.80 kB, gzip 112.81 kB | PASS - 56.2% raw reduction |
| Route loading UI | No chunk boundary | Accessible status fallback; reduced-motion spinner behavior | PASS |
| Repository suggestions | Risk of request bursts/stale results reviewed | 2-char minimum, 180 ms debounce, abort, 8 s timeout, bounded list | PASS |
| Knowledge queries | Reviewed for unbounded retrieval | 200-char query, max 10 results, max 8 normalized terms | PASS |
| Reports/notifications | Reviewed for unbounded tables | Server pagination, max 100 rows | PASS |
| Workflow polling | Reviewed for permanent polling | 2 s only while persisted execution is active | PASS |
| ORM relationship loading | Reviewed obvious dashboard/report/workflow paths | bounded queries plus `selectinload`; no reproduced N+1 | PASS (source/test evidence) |
| Database indexes | Ownership, FK, status/timestamp paths reviewed | Relevant model columns indexed; no speculative migration | PASS (source evidence) |
| Query latency/EXPLAIN | Not measured | Requires representative production-scale data | NOT RUN |
| Browser waterfall/memory | Not measured | Requires authenticated browser/profiler | NOT RUN |
| Large static illustrations | 426 kB-1.51 MB source assets remain | Route loading defers route assets; image recompression not attempted | PARTIAL |

The bundle figures are emitted by the same Vite production build before and
after the route change. They describe initial chunks, not total transferred bytes
after a user visits every route.
