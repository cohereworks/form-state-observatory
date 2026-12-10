<!-- BEGIN GENERATED: evidence-ledger (python3 scripts/ledger.py render) -->

This section is generated from `evidence/ledger/`. Do not edit it by hand; CI fails if it is stale.

### Outcome per engine version

Columns are the two most recent ledgered versions of each engine. `unsupported` means a prerequisite feature was absent, so the hypothesis was not tested; it is never counted as `falsified`. `partial` means the geometry responded but a downstream CSS readout did not. `not captured` means that probe did not exist or did not run for that entry.

| Probe | chromium 156.0.8078.4 | firefox 157.0 | webkit 27.2 |
|---|---|---|---|
| Evidence capture: metric width change | observed | observed | observed |
| Evidence capture: metric label | observed | observed | **falsified** |
| Evidence capture: token shaping and label, `liga` | observed | observed | **partial** |
| Evidence capture: token shaping and label, `calt` | observed | observed | **partial** |
| Evidence capture: order-sensitive shaping | observed | observed | observed |
| Evidence capture: manual `ADDR` axis | observed | observed | observed |
| Evidence capture: scroll-driven `ADDR` | observed | unsupported | observed |
| Evidence capture: static container queries | observed | observed | observed |
| Evidence capture: dynamic container-query invalidation | observed | observed | **partial** |

### Non-observed outcomes, with detail

- firefox 157.0, Evidence capture: scroll-driven `ADDR`: unsupported. `report: "inconclusive: prerequisites unavailable"`
- webkit 27.2, Evidence capture: metric label: falsified. `report: "geometry observed, CSS label failed"`
- webkit 27.2, Evidence capture: token shaping and label, `liga`: partial. `report: "shaping observed, CSS label failed"`
- webkit 27.2, Evidence capture: token shaping and label, `calt`: partial. `report: "shaping observed, CSS label failed"`
- webkit 27.2, Evidence capture: dynamic container-query invalidation: partial. `report: "width changed, query failed to update"`

### Drift between consecutive ledger entries of the same engine

No probe present in two consecutive entries of an engine changed status.

### Ledger entries

| Engine | Version | Playwright | Entry | Captured | Runs | Source |
|---|---|---|---|---|---|---|
| chromium | 156.0.8078.4 | not recorded | [`2026-10-14-a5da30881191.json`](../evidence/ledger/chromium/156.0.8078.4/2026-10-14-a5da30881191.json) | 2026-10-14 | 1 | transcribed on 2026-12-10 from docs/results/2026-10-14-browser-evidence.md (run 38515205128); the raw JSON artifacts had expired and were not recoverable |
| firefox | 157.0 | not recorded | [`2026-10-14-ca09a1072986.json`](../evidence/ledger/firefox/157.0/2026-10-14-ca09a1072986.json) | 2026-10-14 | 1 | transcribed on 2026-12-10 from docs/results/2026-10-14-browser-evidence.md (run 38515205128); the raw JSON artifacts had expired and were not recoverable |
| webkit | 27.2 | not recorded | [`2026-10-14-902a036c8000.json`](../evidence/ledger/webkit/27.2/2026-10-14-902a036c8000.json) | 2026-10-14 | 1 | transcribed on 2026-12-10 from docs/results/2026-10-14-browser-evidence.md (run 38515205128); the raw JSON artifacts had expired and were not recoverable |

<!-- END GENERATED: evidence-ledger -->
