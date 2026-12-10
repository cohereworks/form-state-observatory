<!-- BEGIN GENERATED: evidence-ledger (python3 scripts/ledger.py render) -->

This section is generated from `evidence/ledger/`. Do not edit it by hand; CI fails if it is stale.

### Outcome per engine version

Columns are the two most recent ledgered versions of each engine. `unsupported` means a prerequisite feature was absent, so the hypothesis was not tested; it is never counted as `falsified`. `partial` means the geometry responded but a downstream CSS readout did not. `not captured` means that probe did not exist or did not run for that entry.

| Probe | chromium 156.0.8078.4 | chromium 159.0.8154.6 | firefox 157.0 | firefox 159.0 | webkit 27.2 |
|---|---|---|---|---|---|
| Zero JavaScript: `font-state/v2/index.html` | not captured | observed | not captured | observed | observed |
| Zero JavaScript: `font-state/v1/index.html` | not captured | observed | not captured | observed | observed |
| Zero JavaScript: `container-query/canary.html` | not captured | observed | not captured | observed | observed |
| Zero JavaScript: `geometric-oracles/live-text.html` | not captured | observed | not captured | observed | observed |
| Zero JavaScript: `geometric-oracles/range-and-textarea.html` | not captured | observed | not captured | observed | observed |
| Zero JavaScript: `scheduler-spa/v1/index.html` | not captured | observed | not captured | observed | observed |
| Text length → input width (1em-per-glyph font) | not captured | observed | not captured | observed | observed |
| Text length → CSS label (anchor-size + container query) | not captured | observed | not captured | observed | **falsified** |
| Known token (value set in one piece) → numeric width, `liga` | not captured | observed | not captured | observed | observed |
| Known token (value set in one piece) → numeric width, `calt` | not captured | observed | not captured | observed | observed |
| Known token → CSS label, `liga` | not captured | observed | not captured | observed | **falsified** |
| Known token → CSS label, `calt` | not captured | observed | not captured | observed | **falsified** |
| Token typed key by key → numeric width, `liga` | not captured | **falsified** | not captured | observed (not promoted) | observed (not promoted) |
| Token typed key by key → numeric width, `calt` | not captured | **falsified** | not captured | observed (not promoted) | observed (not promoted) |
| Typed key by key: metric and contextual geometry | not captured | observed | not captured | observed | observed |
| v2 probe inputs reachable by pointer (not covered by meter) | not captured | **falsified** | not captured | **falsified** | **falsified** |
| Order-sensitive contextual shaping → width | not captured | observed | not captured | observed | observed |
| Order-sensitive shaping → CSS label | not captured | observed | not captured | observed | **falsified** |
| Radio → `:has()` → `ADDR` axis → width | not captured | observed | not captured | observed | observed |
| Radio-addressed character → CSS label | not captured | observed | not captured | observed | **falsified** |
| Scroll timeline → progress bar (`timeline-scope`) | not captured | observed | not captured | observed | observed |
| Scroll timeline → `ADDR` axis → width | not captured | observed | not captured | observed | observed |
| Legacy v1 scroll × font-size composition | not captured | observed (not promoted) | not captured | observed (not promoted) | observed (not promoted) |
| Static anchored container queries (5 cases) | not captured | observed | not captured | observed | observed |
| Dynamic input → anchor-size → container query (issue #2) | not captured | observed | not captured | observed | **falsified** |
| System-font text length → CSS label | not captured | observed | not captured | observed | **falsified** |
| Textarea row count → CSS label | not captured | observed | not captured | observed | observed |
| Null result holds: line identity not observable | not captured | observed | not captured | observed | unsupported |
| `control-value()` is parsed | not captured | unsupported | not captured | unsupported | unsupported |
| Range thumb anchor oracle decodes value | not captured | **falsified** | not captured | unsupported | unsupported |
| Textarea `anchored()` fallback oracle decodes rows | not captured | **falsified** | not captured | unsupported | unsupported |
| Scheduler: day/time radios place a card | not captured | observed | not captured | observed | observed |
| Scheduler: one editor open at a time | not captured | observed | not captured | observed | observed |
| Scheduler: drafts row and ready count | not captured | observed | not captured | observed | observed |
| Scheduler: empty text flagged, not counted | not captured | observed | not captured | observed | observed |
| Scheduler: channel select and filters | not captured | observed | not captured | observed | observed |
| Scheduler: list view ordering | not captured | observed | not captured | observed | observed |
| Scheduler: native reset restores defaults | not captured | observed | not captured | observed | observed |
| Evidence capture: metric width change | observed | observed | observed | observed | observed |
| Evidence capture: metric label | observed | observed | observed | observed | **falsified** |
| Evidence capture: token shaping and label, `liga` | observed | observed | observed | observed | **partial** |
| Evidence capture: token shaping and label, `calt` | observed | observed | observed | observed | **partial** |
| Evidence capture: order-sensitive shaping | observed | observed | observed | observed | observed |
| Evidence capture: manual `ADDR` axis | observed | observed | observed | observed | observed |
| Evidence capture: scroll timeline | not captured | observed | not captured | observed | observed |
| Evidence capture: scroll-driven `ADDR` | observed | observed | unsupported | observed | observed |
| Evidence capture: static container queries | observed | observed | observed | observed | observed |
| Evidence capture: dynamic container-query invalidation | observed | observed | observed | observed | **partial** |

### Non-observed outcomes, with detail

- chromium 159.0.8154.6, Token typed key by key → numeric width, `liga`: falsified. `AssertionError: ALICE: 60px typed, expected 96px assert 36 <= 2 + where 36 = abs((60 - (8 * 12)))`
- chromium 159.0.8154.6, Token typed key by key → numeric width, `calt`: falsified. `AssertionError: ALICE: 60px typed, expected 96px assert 36 <= 2 + where 36 = abs((60 - (8 * 12)))`
- chromium 159.0.8154.6, v2 probe inputs reachable by pointer (not covered by meter): falsified. `AssertionError: covered inputs: {'#metric': 'meter metric-meter', '#token': 'readout', '#context': 'readout', '#token-calt': 'readout', '#address-manual': 'input'} assert {'input', 'me...r', 'readout'} == {'input'} Extra items in the left set: 'readout' 'meter metric-meter' Full diff: (-: missing in`
- chromium 159.0.8154.6, `control-value()` is parsed: unsupported. `prerequisite unsupported: content:control-value()`
- chromium 159.0.8154.6, Range thumb anchor oracle decodes value: falsified. `AssertionError: assert {'0': '30 min...minutes', ...} == {'0': '30 min...minutes', ...} Omitting 1 identical items, use -vv to show Differing items: {'3': '30 minutes'} != {'3': '75 minutes'} {'1': '30 minutes'} != {'1': '45 minutes'} {'4': '30 minutes'} != {'4': '90 minutes'} {'2': '30 minutes'} !=`
- chromium 159.0.8154.6, Textarea `anchored()` fallback oracle decodes rows: falsified. `AssertionError: assert {'1': '1', '2...'4': '1', ...} == {'1': '1', '2...'4': '4', ...} Omitting 1 identical items, use -vv to show Differing items: {'3': '1'} != {'3': '3'} {'5': '1'} != {'5': '5+'} {'4': '1'} != {'4': '4'} {'2': '1'} != {'2': '2'} Full diff: (-: missing in left side, +: extra in l`
- firefox 157.0, Evidence capture: scroll-driven `ADDR`: unsupported. `report: "inconclusive: prerequisites unavailable"`
- firefox 159.0, v2 probe inputs reachable by pointer (not covered by meter): falsified. `AssertionError: covered inputs: {'#metric': 'meter metric-meter', '#token': 'readout', '#context': 'readout', '#token-calt': 'readout', '#address-manual': 'input'} assert {'input', 'me...r', 'readout'} == {'input'} Extra items in the left set: 'meter metric-meter' 'readout' Full diff: (-: missing in`
- firefox 159.0, `control-value()` is parsed: unsupported. `prerequisite unsupported: content:control-value()`
- firefox 159.0, Range thumb anchor oracle decodes value: unsupported. `prerequisite unsupported: container-type:anchored`
- firefox 159.0, Textarea `anchored()` fallback oracle decodes rows: unsupported. `prerequisite unsupported: container-type:anchored`
- webkit 27.2, Text length → CSS label (anchor-size + container query): falsified. `AssertionError: assert {'A': 'unclas...unclassified'} == {'A': '1 glyp...': '8 glyphs'} Differing items: {'A': 'unclassified'} != {'A': '1 glyph'} {'ABC': 'unclassified'} != {'ABC': '3 glyphs'} {'ABCDEFGH': 'unclassified'} != {'ABCDEFGH': '8 glyphs'} Full diff: (-: missing in left side, +: extra in `
- webkit 27.2, Known token → CSS label, `liga`: falsified. `AssertionError: ALICE decoded as 'unclassified' assert 'ALICE' in 'unclassified'`
- webkit 27.2, Known token → CSS label, `calt`: falsified. `AssertionError: ALICE decoded as 'unclassified' assert 'ALICE' in 'unclassified'`
- webkit 27.2, v2 probe inputs reachable by pointer (not covered by meter): falsified. `AssertionError: covered inputs: {'#metric': 'meter metric-meter', '#token': 'readout', '#context': 'readout', '#token-calt': 'readout', '#address-manual': 'input'} assert {'input', 'me...r', 'readout'} == {'input'} Extra items in the left set: 'meter metric-meter' 'readout' Full diff: (-: missing in`
- webkit 27.2, Order-sensitive shaping → CSS label: falsified. `AssertionError: assert {'^AB': 'uncl...unclassified'} == {'^AB': 'deco...d: ^BA = 5em'} Differing items: {'^AB': 'unclassified'} != {'^AB': 'decoded: ^AB = 6.5em'} {'^BA': 'unclassified'} != {'^BA': 'decoded: ^BA = 5em'} Full diff: (-: missing in left side, +: extra in left side) { - '^AB': 'decoded`
- webkit 27.2, Radio-addressed character → CSS label: falsified. `AssertionError: assert {1: 'unclassi...unclassified'} == {1: 'ADDR=1: ...ter C (13em)'} Differing items: {1: 'unclassified'} != {1: 'ADDR=1: character A (5em)'} {2: 'unclassified'} != {2: 'ADDR=2: character B (9em)'} {3: 'unclassified'} != {3: 'ADDR=3: character C (13em)'} Full diff: (-: missing in `
- webkit 27.2, Dynamic input → anchor-size → container query (issue #2): falsified. `AssertionError: assert ['unmatched',..., 'unmatched'] == ['unmatched',..., 'unmatched'] At index 1 diff: 'unmatched' != 'matched' Full diff: (-: missing in left side, +: extra in left side) [ 'unmatched', - 'matched', + 'unmatched', ? ++ 'unmatched', ]`
- webkit 27.2, System-font text length → CSS label: falsified. `AssertionError: assert {'0': '≈ 0 ch...0 chars', ...} == {'0': '≈ 0 ch...+ chars', ...} Omitting 1 identical items, use -vv to show Differing items: {'1': '≈ 0 chars'} != {'1': '≈ 1+ chars'} {'21': '≈ 0 chars'} != {'21': '≈ 16+ chars'} {'16': '≈ 0 chars'} != {'16': '≈ 16+ chars'} {'4': '≈ 0 chars'} `
- webkit 27.2, Null result holds: line identity not observable: unsupported. `prerequisite unsupported: signature readouts did not respond (['rows≈1', 'max-line≈1'])`
- webkit 27.2, `control-value()` is parsed: unsupported. `prerequisite unsupported: content:control-value()`
- webkit 27.2, Range thumb anchor oracle decodes value: unsupported. `prerequisite unsupported: container-type:anchored`
- webkit 27.2, Textarea `anchored()` fallback oracle decodes rows: unsupported. `prerequisite unsupported: container-type:anchored`
- webkit 27.2, Evidence capture: metric label: falsified. `no detail recorded`
- webkit 27.2, Evidence capture: token shaping and label, `liga`: partial. `shaping width observed; CSS label did not decode`
- webkit 27.2, Evidence capture: token shaping and label, `calt`: partial. `shaping width observed; CSS label did not decode`
- webkit 27.2, Evidence capture: dynamic container-query invalidation: partial. `anchored width responded; container query stayed stale`

### Drift between consecutive ledger entries of the same engine

- firefox 157.0 (2026-10-14) → 159.0 (2026-12-10), Evidence capture: scroll-driven `ADDR`: unsupported → observed

### Ledger entries

| Engine | Version | Playwright | Entry | Captured | Runs | Source |
|---|---|---|---|---|---|---|
| chromium | 156.0.8078.4 | not recorded | [`2026-10-14-a5da30881191.json`](../evidence/ledger/chromium/156.0.8078.4/2026-10-14-a5da30881191.json) | 2026-10-14 | 1 | transcribed on 2026-12-10 from docs/results/2026-10-14-browser-evidence.md (run 38515205128); the raw JSON artifacts had expired and were not recoverable |
| firefox | 157.0 | not recorded | [`2026-10-14-ca09a1072986.json`](../evidence/ledger/firefox/157.0/2026-10-14-ca09a1072986.json) | 2026-10-14 | 1 | transcribed on 2026-12-10 from docs/results/2026-10-14-browser-evidence.md (run 38515205128); the raw JSON artifacts had expired and were not recoverable |
| webkit | 27.2 | not recorded | [`2026-10-14-902a036c8000.json`](../evidence/ledger/webkit/27.2/2026-10-14-902a036c8000.json) | 2026-10-14 | 1 | transcribed on 2026-12-10 from docs/results/2026-10-14-browser-evidence.md (run 38515205128); the raw JSON artifacts had expired and were not recoverable |
| chromium | 159.0.8154.6 | 1.65.3 | [`2026-12-10-25756c62eb0f.json`](../evidence/ledger/chromium/159.0.8154.6/2026-12-10-25756c62eb0f.json) | 2026-12-10 | 1 | run 48652335977, commit `3e61cce` |
| firefox | 159.0 | 1.65.3 | [`2026-12-10-50b4ab54c0c1.json`](../evidence/ledger/firefox/159.0/2026-12-10-50b4ab54c0c1.json) | 2026-12-10 | 1 | run 48652335977, commit `3e61cce` |
| webkit | 27.2 | 1.65.3 | [`2026-12-10-e405d46eff54.json`](../evidence/ledger/webkit/27.2/2026-12-10-e405d46eff54.json) | 2026-12-10 | 1 | run 48652335977, commit `3e61cce` |

<!-- END GENERATED: evidence-ledger -->
