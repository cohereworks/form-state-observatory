# Work Plan (authoritative)

## Baseline

- [x] Import the prior, independently authored geometric and font-state probes without erasing versions.
- [x] Capture v1 human results as *user reported*, not machine-verified: metric PASS; token undecoded; positional shaping PASS; scroll-to-font scaling PASS (corrected false negative).
- [x] Add original font generators and HarfBuzz verification source.
- [x] Add read-only cross-browser Playwright evidence collection and CI entry point.
- [x] Inspect Chromium, Firefox and WebKit Actions runs, correct prerequisite classification, and record results in [2026-10-14 browser evidence](docs/results/2026-10-14-browser-evidence.md).

## First automated findings

- [x] Cross-engine native font shaping, order-sensitive geometry, and manual variable-font `ADDR` addressing confirmed by CI.
- [x] Scroll → `ADDR` → geometry confirmed in Chromium and WebKit; Firefox reports unsupported prerequisites, not falsification.
- [x] WebKit dynamic `anchor-size()`/container-query invalidation discrepancy isolated; track reduction in [issue #2](https://github.com/cohereworks/form-state-observatory/issues/2).
- [x] Publish per-engine GitHub Actions summaries without converting non-gating research hypotheses into required tests.
- [x] Preserve machine-readable evidence beyond GitHub Actions' 30-day artifact retention without broadening untrusted PR workflow privileges: [`evidence/ledger/`](evidence/README.md), appended by the scheduled, main-only [Engine rerun](.github/workflows/engine-rerun.yml) workflow; pull-request workflows stay read-only ([issue #3](https://github.com/cohereworks/form-state-observatory/issues/3); residue R9, R10).

## Hypotheses

- [x] Distinguish token shaping from CSS classification: both `liga` and `calt` decode successfully in Chromium/Firefox, but WebKit records correct geometric widths while its anchored container-query labels remain `unclassified`.
- [x] Confirm CSS-selected `ADDR` variation changes browser shaping and width with the live string fixed in Chromium, Firefox, and WebKit.
- [x] Observe scroll-timeline → `ADDR` → glyph-width address gating in Chromium and WebKit; Firefox lacks the required timeline/scope features. Do not count unsupported as falsified.
- [x] Assess textarea row-count vs line-identity observability and characterize layout/scroll constraints: row count and longest line are observable and saturate at the decoder's last threshold; line identity is not observable through geometry ([findings](docs/FINDINGS.md), section 3; residue R4, R5).
- [x] Develop a small social scheduling SPA with form-state-only presentation changes after primitive capabilities are measured: [`experiments/scheduler-spa/v1/`](experiments/scheduler-spa/v1/HISTORY.md), a bounded V1 (residue R7).

## CI gate semantics

Basic HTML reachability, event-driven editable control mutation and font generation are **required**. New browser feature experiments are **non-gating observations** until their preconditions and portability are established. Promote capabilities to explicit regression assertions only after reproducibility review. Preserve both successes and failures.

### How the semantics are implemented (rc1, 2026-12-10)

The paragraph above is unchanged and remains the rule. It is now carried by two test markers and one declaration:

- **Required on every engine:** HTML reachability, event-driven editable control mutation, and font generation (`tests/test_browser.py` baseline assertions, `tests/test_fonts.py`), plus repository integrity checks that are not browser hypotheses: the evidence ledger verifies, the generated findings section is current, the launched engine is the declared pin, and workflows keep least authority.
- **Promoted capabilities** (`@promoted`, `tests/test_capabilities.py`): explicit regression assertions. Promotion followed a reproducibility review on 2026-12-10 and is scoped to the engines named in [`.cohere/engines.json`](.cohere/engines.json) `gatingEngines`, currently Chromium only, at the declared version. On Firefox and WebKit the same tests run and are recorded as non-gating observations. The demo storyboard may only show promoted capabilities.
- **Non-gating observations** (`@observation`, and every research classification inside `tests/test_browser.py`): never gate on any engine. Their outcomes are ledgered as `observed`, `falsified`, `unsupported`, `partial`, or `error`.

Review basis for the Chromium promotions: the font-state and container-query capabilities were reproduced in four CI runs on 2026-10-14 (Chromium 156) and again in the ledgered CI runs of this branch (declared pin); the live-text, typed-entry, and scheduler capabilities were reproduced in the five ledgered CI runs of this branch (listed in [RELEASE.md](RELEASE.md)) and locally. Promotion on a second engine needs the same review against the ledger and is residue R8.

## Bounds closed at rc1 (2026-12-10)

This round of experimentation is closed. Every item above is checked or carried below. Nothing else is pending.

## Open residue

Each item states what is unresolved and the next experiment. Per-engine status for every item is in the generated section of [docs/FINDINGS.md](docs/FINDINGS.md).

- **R1. WebKit container queries on `anchor-size()` boxes ([issue #2](https://github.com/cohereworks/form-state-observatory/issues/2)).** Narrowed in this round: the failure is present at initial load, and in WebKit 27.2 the query result follows the `anchor-size()` fallback argument instead of the anchored width (findings F4). The issue's title and its "dynamic invalidation" framing are therefore out of date. Unresolved: whether this is an engine bug or permitted behavior, and why the height-based row-count readout is the one case that works. Next experiment: vary the fallback over three values and confirm the readout tracks it; compare width and height queries with and without a fallback; read the container-query and anchor-positioning specifications on evaluation order; then report upstream with `canary-fallback.html`, which needs no generated font for its first two cases.
- **R2. Ligature tokens typed key by key.** Unresolved: why many-to-one substitutions (`liga` and `calt` tokens) do not form when a token is typed one keystroke at a time into an emptied field, although they form when the value arrives in one piece, and although one-to-one and contextual substitutions survive typing. This matches the original human report for v1 probe 2. Next experiment: a minimal page with one input and one ligature font; vary insertion method (keystrokes, paste, IME commit, `fill`), caret position, and a forced reflow; record per engine.
- **R3. Anchor-fallback oracles (`range-and-textarea.html`).** Unresolved: the range and textarea readouts stay at their lowest state although `container-type: anchored` is supported. Cause not isolated. Next experiment: un-nest the eight probes (each `position: fixed` probe is a descendant of the others) and test one predicate at a time.
- **R4. Line identity and `line-at(n)`.** No measured channel exposes which line is which. Next experiment: a newline-aware contextual font plus the `ADDR` axis, to test whether one addressed line of a textarea can be made the only contributor to width. This is a hypothesis; nothing supports it yet.
- **R5. Layout and scroll constraints of the textarea readouts.** Characterized only for explicit lines with `wrap="off"`, up to the decoder's last threshold. Not measured: soft wrapping, scrolled textareas past `max-block-size`, zoom, and non-monospace fonts. Next experiment: add those four cases to `tests/test_capabilities.py` as observations.
- **R6. Pointer reachability in font-state v2.** The meter overlays the input in several cards, so a click at the input's center lands on the meter. Keyboard focus works. v2 is kept unedited for provenance. Next experiment: a v3 fork with room below the anchor or `pointer-events: none` on meters, then promote the pointer test.
- **R7. Scheduler beyond V1.** Not built or measured: assistive-technology behavior (visual order differs from DOM order in list view), conflict flagging, more than four posts, persistence. Next experiment: screen-reader and keyboard walkthrough of v1, recorded as user-observed evidence; then decide the imperative boundary (strategic question 1 in [RELEASE.md](RELEASE.md)).
- **R8. Cross-engine promotion.** Capabilities gate on Chromium only. Next step: after several weekly reruns, review the ledger and promote the capabilities that are stable on Firefox and WebKit (strategic question 2).
- **R9. Engine rerun and release workflows are unexercised.** `engine-rerun.yml` and `release.yml` can only run from the default branch or a tag, so neither has run. Next step: after merge, dispatch *Engine rerun* once and confirm the ledger commit lands on `main`.
- **R10. Raw artifacts still expire.** The ledger keeps JSON results and screenshot hashes; screenshots, traces, and the demo recording live 30 days in Actions. Next step if they matter: publish them as release assets when a tag is cut (strategic question 3).
- **R11. Unimplemented or absent platform features.** `control-value()` is parsed by no measured engine; scroll timelines are absent in the measured Firefox. Both are re-evaluated automatically by every rerun; nothing to do until the ledger shows a change.
- **R12. Real-browser and human evidence.** Automated results come from Playwright's engine builds on Linux, which are not Chrome, Firefox release channels on other platforms, or Safari. No human observation has been recorded since font-state v1. Next experiment: a short manual protocol on desktop Safari, iOS Safari, and Android Chrome, recorded as user-observed evidence.
