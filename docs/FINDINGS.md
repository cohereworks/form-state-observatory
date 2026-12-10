# Findings

Status at `0.1.0-rc.1`, written 2026-12-10. Sections 1 to 5 are written by hand. Section 6 is generated from the [evidence ledger](../evidence/README.md) and is the authority for per-version outcomes; if the prose and section 6 disagree, the prose is stale ([ENGINE-UPDATES.md](ENGINE-UPDATES.md)).

## 1. Research question

How much interactive application state and presentation can a browser express without application JavaScript, using HTML form controls as the mutable state and CSS as the observer? Which capabilities are specific to one browser engine, and which require an imperative boundary?

## 2. Method

**Subjects.** Zero-JavaScript HTML and CSS pages under `experiments/`. Probe fonts are generated from source (`experiments/font-state/v2/generate_fonts.py`) and act as finite transducers from text to glyph advance.

**Instrument.** Playwright drives native input (typing, checking, selecting, clicking, scrolling) and reads geometry and computed style. It never implements the effect being measured. Tests check that every subject page has no `script` element, no inline event handler, and no `javascript:` URL.

**Engines.** Playwright 1.65.3 builds of Chromium 159.0.8154.6, Firefox 159.0, and WebKit 27.2 on Linux x86-64 GitHub Actions runners (the [declared pin](../.cohere/engines.json)). Development also used a local Chromium 158.0.8127.88; local results are named as such and are not in the ledger. Firefox and WebKit were not available locally: everything stated about them comes from CI.

**Evidence levels.** Each finding carries the strongest level it has earned.

| Level | Meaning here |
|---|---|
| hypothesis | Derived from specifications or reasoning; not measured |
| user-observed | A person reported it in a named browser; not reproduced by machine |
| automated | Reproduced by the test suite on at least one engine at a recorded version |
| cross-engine | Automated with the same outcome on Chromium, Firefox, and WebKit at the declared pin |

"Cross-engine" means three Playwright engine builds on one operating system at one version each. It does not mean Chrome, Safari, or any mobile browser.

**Outcome vocabulary.** `observed`: the expected behavior was measured. `falsified`: the prerequisites were present and the expected behavior did not occur. `unsupported`: a prerequisite feature was absent (`CSS.supports` false) or the readout the test depends on did not respond, so the hypothesis was not tested. `partial`: geometry responded and a downstream CSS readout did not. A **null result** is a measured absence of an effect (for example, no observable difference between two inputs); it is reported as a finding, not as a failure. These are never merged.

**Runs.** The outcomes below come from the ledger entries of five CI runs on 2026-12-10 (48652335977, 48654259072, 48655847637, 48657564903, 48659268615), listed in section 6. Each run after the first added or corrected a probe, so each has its own entries; probes present in several runs had the same outcome in each, apart from the one reclassification described in section 5. Run 48651079757 (commit `a227ac4`) measured the same behaviors; its Chromium job failed because three assertions demanded exact pixel widths (finding F9) and it is not ledgered. The 2026-10-14 results are in the ledger only as a labeled transcription of the [frozen report](results/2026-10-14-browser-evidence.md), because their raw artifacts had expired.

## 3. Findings

### F1. Form state alone can drive a small application's presentation. Level: cross-engine.

The [form-state scheduler](../experiments/scheduler-spa/v1/HISTORY.md) uses radio buttons, checkboxes, a select, a required text input, and a reset button as its only state, and `:has()`, sibling combinators, grid placement, and `order` as its only logic. Seven behaviors (placement by day and time, one open editor, drafts row with a ready count, validity flag, channel relabel and filters, list view, native reset) were `observed` on all three engines.

Limits measured or inherent: capacity is fixed in the markup; text is never copied or compared; the count costs one selector per value; list view reorders visually but not in DOM, focus, or reading order. Not measured: assistive technology, touch input, persistence.

### F2. OpenType shaping turns bounded text into geometry. Level: cross-engine, for values that arrive in one piece.

With `field-sizing: content`, the width of an input in a probe font is a function of its text:

- character count (1em per glyph): 16px for one character, 128px for eight, on all three engines;
- known tokens through many-to-one `liga` or `calt` substitution: ALICE, BOB, CAROL, DAVE give 96, 144, 192, 240px on all three engines **when the value is set in one piece** (Playwright `fill`, or one text insertion);
- order-sensitive contextual substitution: `^AB` and `^BA` give different widths on all three engines.

### F3. Ligature tokens typed key by key do not form in Chromium. Level: automated; engine-dependent; adverse.

When the same tokens are typed one keystroke at a time into an emptied field, Chromium 159 renders them unligated (ALICE 60px, BOB 36px, CAROL 60px, DAVE 48px: one 12px glyph per letter), for both `liga` and `calt`, and they stay unligated after blur. Local Chromium 158 behaved the same. Firefox 159 and WebKit 27.2 form the ligatures when typed (96, 144, 192, 240px). One-to-one and contextual substitutions survive typing on all three engines.

This agrees with the only human report in the repository (font-state v1, probe 2, typed in a Chrome-family browser: "geometry changes; token decoding never classifies"; level: user-observed), which the earlier automated evidence appeared to contradict because it used `fill`. The earlier "observed" for tokens was correct only for one-piece insertion. The cause is not isolated (residue R2). A person typing into the token probes in Chromium will not see the effect that F2 describes.

### F4. Decoding geometry back into CSS state is engine-dependent: WebKit's container query follows the `anchor-size()` fallback. Level: automated on Chromium and Firefox; falsified on WebKit.

Copying an input's width to a sibling with `anchor-size()` and classifying it with container queries produces correct labels (glyph count, token name, contextual order, addressed character, system-font length) on Chromium 159 and Firefox 159. On WebKit 27.2 the same labels stay at their default (`unclassified`, `≈ 0 chars`) although the measured widths are correct. This is [issue #2](https://github.com/cohereworks/form-state-observatory/issues/2), and two reductions made in this round change its description:

1. **It is not only dynamic.** On WebKit the labels are already wrong at initial load, before any edit (probe "CSS labels correct at initial load").
2. **The query result follows the fallback argument, not the anchored width.** In [`canary-fallback.html`](../experiments/container-query/canary-fallback.html) nothing is edited and each fallback disagrees with its anchor. With `@container (min-width: 100px)`, WebKit 27.2 reports:

   | Case | Box width measured | Expected | WebKit 27.2 |
   |---|---|---|---|
   | anchor 140px, fallback 20px | 140px | matched | **unmatched** |
   | anchor 20px, fallback 140px | 20px | unmatched | **matched** |
   | unedited input anchor (128px), fallback 0px | 128px | matched | **unmatched** |

   Chromium 159 gives the expected result in all three cases. Firefox 159 gives the expected result in the two font-free cases. Its unedited input anchor measured 77px instead of 128px in every run, which is the width of the same eight characters in the fallback monospace font, so the third case was not tested on Firefox; the cause is not isolated.

The 2026-10-14 reading ("the five static canaries pass, so dynamic invalidation is at fault") is superseded: those five cases all used a fallback equal to the expected width, so they could not detect this. Every WebKit label failure in section 6 uses a `0px` fallback or none, which is consistent with the same behavior. Stated as an observation: in WebKit 27.2 the box is laid out at the anchored width while the container query evaluates as if the width were the fallback. Whether that is an engine bug or behavior the specifications permit has not been checked, so it remains a candidate divergence (residue R1).

One exception was measured and is not explained: on WebKit the textarea row-count label (height through `anchor-size()` with no fallback, into a `container-type: size` box) does update, while the width-based readout with no fallback on the same page does not.

### F5. A radio button can address one character of an unchanged string. Level: cross-engine for geometry; label as F4.

`:has(#addr-N:checked)` sets a variable-font `ADDR` axis, and GSUB feature variations keep only the addressed character's advance: 60, 108, 156px for addresses 1 to 3, on all three engines, with the input value still `^ABC`. The CSS label of the addressed character decodes on Chromium and Firefox and not on WebKit.

### F6. Scroll position can drive the same axis. Level: cross-engine at the pin; previously unsupported in Firefox.

A named scroll timeline shared through `timeline-scope` moves a progress bar and animates the `ADDR` axis (48px to 156px) on all three engines. In Firefox 157 (2026-10-14) the prerequisites were absent and the result was `unsupported`; in Firefox 159 they are present and the result is `observed`. This is the one drift the ledger records so far, and it is the reason `unsupported` is kept apart from `falsified`. The legacy v1 composition (animated input inside its own scroller) is also `observed` on all three engines; it stays an unpromoted observation because the original human report was a corrected false negative.

### F7. Textarea: cardinality is observable, identity is not. Level: automated on Chromium and Firefox; null result.

A content-sized textarea with `wrap="off"` exposes its row count (1, 2, 3, 5 rows decode correctly; 10 rows saturate at the decoder's last threshold, "8+") and one long line does not count as several. Row count is `observed` on all three engines. Adding width gives a signature (rows, longest line).

Null result: three different texts with the same signature (`aaa⏎bbbbbb`, `bbbbbb⏎aaa`, `xyz⏎qrstuv`) produce identical readouts, width, and height on Chromium and Firefox. Which line is which is not observable through geometry, so no line can be addressed. On WebKit the signature readouts did not respond at all, so the question was `unsupported` there, not answered. Soft wrapping, scrolling past the maximum height, zoom, and proportional fonts were not measured (residue R5).

### F8. Results that did not hold or could not be tested

- **Anchor-fallback oracles** (`range-and-textarea.html`; `position-try-fallbacks` with `anchored()` container queries). `falsified` on Chromium 159: the range readout stays at its lowest state for every value and the row readout stays at 1, although `container-type: anchored` is supported. `unsupported` on Firefox 159 and WebKit 27.2, where `container-type: anchored` is absent. The page's design, not necessarily the mechanism, is what failed; cause not isolated (residue R3). Level: automated, adverse.
- **`control-value()`**: `unsupported` on all three engines (not parsed). Level: hypothesis.
- **Pointer reachability of the v2 probe inputs**: `falsified` on all three engines. The anchored meter overlays the metric, token, and context inputs, so a click at an input's center hits the meter. Keyboard focus is unaffected. v2 is kept unedited for provenance (residue R6). Level: cross-engine, adverse.

### F9. Rendered widths are platform-sensitive at small sizes. Level: automated; adverse for decoder margins.

On the CI runners, Chromium 159 renders the 10px contextual probe 1 to 4px above nominal (`^` 21, `^A` 27, `^AB` 68, `^BA` 53, `^CBA` 159, `^ABC` 309px against nominal 20, 25, 65, 50, 155, 305px). Firefox and WebKit on the same runners, and local Chromium 158, render nominal widths. The page's container-query intervals still classify every case, but `^` (interval 18 to 21px) and `^A` (22 to 27px) sit exactly on the upper bound. The 16px and 12px probes measured nominal everywhere. The cause (most likely per-glyph advance rounding under the runner's font configuration) was not isolated. Decoders built on pixel thresholds need margins sized for this, and tests must assert the decoder's interval, not a pixel value.

### F10. Apparatus findings

- **Probe fonts are byte-reproducible only with a fixed source date.** Two local builds without `SOURCE_DATE_EPOCH` produced different files; two builds with it produced identical files (tested in `tests/test_fonts.py`). CI sets it.
- **Actions artifacts are not an archive.** On 2026-12-10 the artifact listings for the 2026-10-14 runs were empty. The ledger was built for this reason ([issue #3](https://github.com/cohereworks/form-state-observatory/issues/3)).

## 4. Answers to the question, as far as the evidence goes

1. **How much can be expressed?** Finite state held in native controls, and any presentation that is a selector-computable function of it: placement, visibility, mutual exclusion, validity, small counts, alternate views, reset. This held on all three engines. Bounded properties of *text* (length, membership in a small vocabulary, order within a short string, row count) can be turned into geometry by a font; turning that geometry back into CSS state held on two engines.
2. **What is engine-specific?** Classifying anchor-sized geometry with container queries (WebKit 27.2 evaluates the query as if the width were the `anchor-size()` fallback); forming many-to-one ligatures during key-by-key typing (fails on Chromium 159); `container-type: anchored` (Chromium only, and the one design tested did not work); scroll timelines (present on all three at the pin, absent in Firefox two versions earlier).
3. **What needs an imperative boundary?** Nothing measured here can allocate a new item, copy or compare free text, identify a line of a textarea, persist state, or talk to a server. Those are where script or a server round trip is required. This is a statement about what was tried, not a proof of impossibility.

## 5. Limits

- One operating system, one runner image, one version per engine at the pin, headless. Playwright's WebKit build on Linux is not Safari; its Chromium is not Chrome.
- Each ledgered result is one run per entry plus the reconfirmations counted in section 6. No statistical claim is made; the behaviors are deterministic layout, and no flakiness was seen across the CI runs of this branch, but that is a small sample.
- Promoted capabilities are regression-asserted on Chromium only. On Firefox and WebKit, "observed" is a recorded observation that nothing yet prevents from regressing silently until the next rerun.
- No human observation has been recorded since font-state v1, and none on current engines. No accessibility evaluation of any page has been done.
- Root causes are not established for F3, F4, F8 (oracles), or F9. Each is stated as an observation with its measurements; the explanations offered are hypotheses.
- Two commit messages on this branch (`84174e7`, `7066f30`) attribute the Firefox 77px measurement to a font that had not finished loading. That explanation was not confirmed: neither a layout flush before waiting for fonts nor polling for three seconds changed the measurement, and the flush was removed again. The ledger entries of runs 48655847637 and 48657564903 record that probe as `falsified` on Firefox because of the width precondition, not because the query misbehaved; later entries record it as two probes, with the untested case as `unsupported`.
- The transcribed 2026-10-14 entries carry only what the written report states; their apparatus hash and Playwright version are not recorded.
- The Engine rerun and Release gate workflows have not run, because they can only start from the default branch or a tag.

## 6. Per-engine outcomes (generated)

<!-- BEGIN GENERATED: evidence-ledger (python3 scripts/ledger.py render) -->

This section is generated from `evidence/ledger/`. Do not edit it by hand; CI fails if it is stale.

### Outcome per engine version

Columns are the two most recent ledgered versions of each engine. `unsupported` means a prerequisite feature was absent or a precondition of the probe was not met, so the hypothesis was not tested; it is never counted as `falsified`. `partial` means the geometry responded but a downstream CSS readout did not. `not captured` means that probe did not exist or did not run for that entry.

| Probe | chromium 156.0.8078.4 | chromium 159.0.8154.6 | firefox 157.0 | firefox 159.0 | webkit 27.2 |
|---|---|---|---|---|---|
| Zero JavaScript: `font-state/v2/index.html` | not captured | observed | not captured | observed | observed |
| Zero JavaScript: `font-state/v1/index.html` | not captured | observed | not captured | observed | observed |
| Zero JavaScript: `container-query/canary.html` | not captured | observed | not captured | observed | observed |
| Zero JavaScript: `container-query/canary-fallback.html` | not captured | observed | not captured | observed | observed |
| Zero JavaScript: `geometric-oracles/live-text.html` | not captured | observed | not captured | observed | observed |
| Zero JavaScript: `geometric-oracles/range-and-textarea.html` | not captured | observed | not captured | observed | observed |
| Zero JavaScript: `scheduler-spa/v1/index.html` | not captured | observed | not captured | observed | observed |
| CSS labels correct at initial load, before any edit | not captured | observed (not promoted) | not captured | observed (not promoted) | **falsified** |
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
| Static query uses anchored width, not the `anchor-size()` fallback (font-free cases) | not captured | observed (not promoted) | not captured | observed (not promoted) | **falsified** |
| Static query follows an unedited input anchor | not captured | observed (not promoted) | not captured | unsupported | **falsified** |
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
- chromium 159.0.8154.6, v2 probe inputs reachable by pointer (not covered by meter): falsified. `AssertionError: covered inputs: {'#metric': 'meter metric-meter', '#token': 'readout', '#context': 'readout', '#token-calt': 'readout', '#address-manual': 'input'} assert {'input', 'me...r', 'readout'} == {'input'} Extra items in the left set: 'meter metric-meter' 'readout' Full diff: (-: missing in`
- chromium 159.0.8154.6, `control-value()` is parsed: unsupported. `prerequisite unsupported: content:control-value()`
- chromium 159.0.8154.6, Range thumb anchor oracle decodes value: falsified. `AssertionError: assert {'0': '30 min...minutes', ...} == {'0': '30 min...minutes', ...} Omitting 1 identical items, use -vv to show Differing items: {'3': '30 minutes'} != {'3': '75 minutes'} {'1': '30 minutes'} != {'1': '45 minutes'} {'4': '30 minutes'} != {'4': '90 minutes'} {'2': '30 minutes'} !=`
- chromium 159.0.8154.6, Textarea `anchored()` fallback oracle decodes rows: falsified. `AssertionError: assert {'1': '1', '2...'4': '1', ...} == {'1': '1', '2...'4': '4', ...} Omitting 1 identical items, use -vv to show Differing items: {'3': '1'} != {'3': '3'} {'4': '1'} != {'4': '4'} {'5': '1'} != {'5': '5+'} {'2': '1'} != {'2': '2'} Full diff: (-: missing in left side, +: extra in l`
- firefox 157.0, Evidence capture: scroll-driven `ADDR`: unsupported. `report: "inconclusive: prerequisites unavailable"`
- firefox 159.0, v2 probe inputs reachable by pointer (not covered by meter): falsified. `AssertionError: covered inputs: {'#metric': 'meter metric-meter', '#token': 'readout', '#context': 'readout', '#token-calt': 'readout', '#address-manual': 'input'} assert {'input', 'me...r', 'readout'} == {'input'} Extra items in the left set: 'readout' 'meter metric-meter' Full diff: (-: missing in`
- firefox 159.0, Static query follows an unedited input anchor: unsupported. `prerequisite unsupported: unedited input anchor measured 77.1px, not 128px`
- firefox 159.0, `control-value()` is parsed: unsupported. `prerequisite unsupported: content:control-value()`
- firefox 159.0, Range thumb anchor oracle decodes value: unsupported. `prerequisite unsupported: container-type:anchored`
- firefox 159.0, Textarea `anchored()` fallback oracle decodes rows: unsupported. `prerequisite unsupported: container-type:anchored`
- webkit 27.2, CSS labels correct at initial load, before any edit: falsified. `AssertionError: assert {'metric HELL...unclassified'} == {'metric HELL...cter A (5em)'} Differing items: {'metric HELLO': 'unclassified'} != {'metric HELLO': '5 glyphs'} {'address 1': 'unclassified'} != {'address 1': 'ADDR=1: character A (5em)'} {'token ALICE': 'unclassified'} != {'token ALICE': 'de`
- webkit 27.2, Text length → CSS label (anchor-size + container query): falsified. `AssertionError: assert {'A': 'unclas...unclassified'} == {'A': '1 glyp...': '8 glyphs'} Differing items: {'A': 'unclassified'} != {'A': '1 glyph'} {'ABC': 'unclassified'} != {'ABC': '3 glyphs'} {'ABCDEFGH': 'unclassified'} != {'ABCDEFGH': '8 glyphs'} Full diff: (-: missing in left side, +: extra in `
- webkit 27.2, Known token → CSS label, `liga`: falsified. `AssertionError: ALICE decoded as 'unclassified' assert 'ALICE' in 'unclassified'`
- webkit 27.2, Known token → CSS label, `calt`: falsified. `AssertionError: ALICE decoded as 'unclassified' assert 'ALICE' in 'unclassified'`
- webkit 27.2, v2 probe inputs reachable by pointer (not covered by meter): falsified. `AssertionError: covered inputs: {'#metric': 'meter metric-meter', '#token': 'readout', '#context': 'readout', '#token-calt': 'readout', '#address-manual': 'input'} assert {'input', 'me...r', 'readout'} == {'input'} Extra items in the left set: 'meter metric-meter' 'readout' Full diff: (-: missing in`
- webkit 27.2, Order-sensitive shaping → CSS label: falsified. `AssertionError: assert {'^AB': 'uncl...unclassified'} == {'^AB': 'deco...d: ^BA = 5em'} Differing items: {'^AB': 'unclassified'} != {'^AB': 'decoded: ^AB = 6.5em'} {'^BA': 'unclassified'} != {'^BA': 'decoded: ^BA = 5em'} Full diff: (-: missing in left side, +: extra in left side) { - '^AB': 'decoded`
- webkit 27.2, Radio-addressed character → CSS label: falsified. `AssertionError: assert {1: 'unclassi...unclassified'} == {1: 'ADDR=1: ...ter C (13em)'} Differing items: {1: 'unclassified'} != {1: 'ADDR=1: character A (5em)'} {2: 'unclassified'} != {2: 'ADDR=2: character B (9em)'} {3: 'unclassified'} != {3: 'ADDR=3: character C (13em)'} Full diff: (-: missing in `
- webkit 27.2, Dynamic input → anchor-size → container query (issue #2): falsified. `AssertionError: assert ['unmatched',..., 'unmatched'] == ['unmatched',..., 'unmatched'] At index 1 diff: 'unmatched' != 'matched' Full diff: (-: missing in left side, +: extra in left side) [ 'unmatched', - 'matched', + 'unmatched', ? ++ 'unmatched', ]`
- webkit 27.2, Static query uses anchored width, not the `anchor-size()` fallback (font-free cases): falsified. `AssertionError: assert {'wideAnchor'...r': 'matched'} == {'wideAnchor'...: 'unmatched'} Differing items: {'narrowAnchor': 'matched'} != {'narrowAnchor': 'unmatched'} {'wideAnchor': 'unmatched'} != {'wideAnchor': 'matched'} Full diff: (-: missing in left side, +: extra in left side) { - 'wideAnchor':`
- webkit 27.2, Static query follows an unedited input anchor: falsified. `AssertionError: assert 'unmatched' == 'matched' - matched + unmatched ? ++`
- webkit 27.2, System-font text length → CSS label: falsified. `AssertionError: assert {'0': '≈ 0 ch...0 chars', ...} == {'0': '≈ 0 ch...+ chars', ...} Omitting 1 identical items, use -vv to show Differing items: {'4': '≈ 0 chars'} != {'4': '≈ 4+ chars'} {'16': '≈ 0 chars'} != {'16': '≈ 16+ chars'} {'1': '≈ 0 chars'} != {'1': '≈ 1+ chars'} {'21': '≈ 0 chars'} !=`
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
- firefox 159.0 (2026-12-10) → 159.0 (2026-12-10), Static query uses anchored width, not the `anchor-size()` fallback (font-free cases): falsified → observed

### Ledger entries

| Engine | Version | Playwright | Entry | Captured | Runs | Source |
|---|---|---|---|---|---|---|
| chromium | 156.0.8078.4 | not recorded | [`2026-10-14-a5da30881191.json`](../evidence/ledger/chromium/156.0.8078.4/2026-10-14-a5da30881191.json) | 2026-10-14 | 1 | transcribed on 2026-12-10 from docs/results/2026-10-14-browser-evidence.md (run 38515205128); the raw JSON artifacts had expired and were not recoverable |
| firefox | 157.0 | not recorded | [`2026-10-14-ca09a1072986.json`](../evidence/ledger/firefox/157.0/2026-10-14-ca09a1072986.json) | 2026-10-14 | 1 | transcribed on 2026-12-10 from docs/results/2026-10-14-browser-evidence.md (run 38515205128); the raw JSON artifacts had expired and were not recoverable |
| webkit | 27.2 | not recorded | [`2026-10-14-902a036c8000.json`](../evidence/ledger/webkit/27.2/2026-10-14-902a036c8000.json) | 2026-10-14 | 1 | transcribed on 2026-12-10 from docs/results/2026-10-14-browser-evidence.md (run 38515205128); the raw JSON artifacts had expired and were not recoverable |
| chromium | 159.0.8154.6 | 1.65.3 | [`2026-12-10-25756c62eb0f.json`](../evidence/ledger/chromium/159.0.8154.6/2026-12-10-25756c62eb0f.json) | 2026-12-10 | 1 | run 48652335977, commit `3e61cce` |
| firefox | 159.0 | 1.65.3 | [`2026-12-10-50b4ab54c0c1.json`](../evidence/ledger/firefox/159.0/2026-12-10-50b4ab54c0c1.json) | 2026-12-10 | 1 | run 48652335977, commit `3e61cce` |
| webkit | 27.2 | 1.65.3 | [`2026-12-10-e405d46eff54.json`](../evidence/ledger/webkit/27.2/2026-12-10-e405d46eff54.json) | 2026-12-10 | 1 | run 48652335977, commit `3e61cce` |
| chromium | 159.0.8154.6 | 1.65.3 | [`2026-12-10-7be4392d12ba.json`](../evidence/ledger/chromium/159.0.8154.6/2026-12-10-7be4392d12ba.json) | 2026-12-10 | 1 | run 48654259072, commit `847882b` |
| firefox | 159.0 | 1.65.3 | [`2026-12-10-19ce4f6ab093.json`](../evidence/ledger/firefox/159.0/2026-12-10-19ce4f6ab093.json) | 2026-12-10 | 1 | run 48654259072, commit `847882b` |
| webkit | 27.2 | 1.65.3 | [`2026-12-10-448666bf462f.json`](../evidence/ledger/webkit/27.2/2026-12-10-448666bf462f.json) | 2026-12-10 | 1 | run 48654259072, commit `847882b` |
| chromium | 159.0.8154.6 | 1.65.3 | [`2026-12-10-51463275c6c4.json`](../evidence/ledger/chromium/159.0.8154.6/2026-12-10-51463275c6c4.json) | 2026-12-10 | 1 | run 48655847637, commit `b12ee15` |
| firefox | 159.0 | 1.65.3 | [`2026-12-10-1aaba894083c.json`](../evidence/ledger/firefox/159.0/2026-12-10-1aaba894083c.json) | 2026-12-10 | 1 | run 48655847637, commit `b12ee15` |
| webkit | 27.2 | 1.65.3 | [`2026-12-10-4f23b9565260.json`](../evidence/ledger/webkit/27.2/2026-12-10-4f23b9565260.json) | 2026-12-10 | 1 | run 48655847637, commit `b12ee15` |
| chromium | 159.0.8154.6 | 1.65.3 | [`2026-12-10-61d24d764491.json`](../evidence/ledger/chromium/159.0.8154.6/2026-12-10-61d24d764491.json) | 2026-12-10 | 1 | run 48657564903, commit `7066f30` |
| firefox | 159.0 | 1.65.3 | [`2026-12-10-e899835aeca6.json`](../evidence/ledger/firefox/159.0/2026-12-10-e899835aeca6.json) | 2026-12-10 | 1 | run 48657564903, commit `7066f30` |
| webkit | 27.2 | 1.65.3 | [`2026-12-10-b5a6a89b96c6.json`](../evidence/ledger/webkit/27.2/2026-12-10-b5a6a89b96c6.json) | 2026-12-10 | 1 | run 48657564903, commit `7066f30` |
| chromium | 159.0.8154.6 | 1.65.3 | [`2026-12-10-bb7797da9941.json`](../evidence/ledger/chromium/159.0.8154.6/2026-12-10-bb7797da9941.json) | 2026-12-10 | 1 | run 48659268615, commit `096d49a` |
| firefox | 159.0 | 1.65.3 | [`2026-12-10-6a0ac0f6369d.json`](../evidence/ledger/firefox/159.0/2026-12-10-6a0ac0f6369d.json) | 2026-12-10 | 1 | run 48659268615, commit `096d49a` |
| webkit | 27.2 | 1.65.3 | [`2026-12-10-f4d8d500fda9.json`](../evidence/ledger/webkit/27.2/2026-12-10-f4d8d500fda9.json) | 2026-12-10 | 1 | run 48659268615, commit `096d49a` |

<!-- END GENERATED: evidence-ledger -->
