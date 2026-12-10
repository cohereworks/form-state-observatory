# Form-State Observatory

[![Browser probes](https://github.com/cohereworks/form-state-observatory/actions/workflows/browser-evidence.yml/badge.svg)](https://github.com/cohereworks/form-state-observatory/actions/workflows/browser-evidence.yml)

A public, MIT-licensed **experimental workbench** investigating HTML form state as a declarative UI substrate: CSS `:has()`, container and scroll-state queries, native transitions, OpenType shaping, variable-font axes, and layout-based observation.

**Question:** How much interactive application state and presentation can a browser express without application JavaScript? Which capabilities are browser-specific, and which require an imperative boundary?

**Answer so far:** [docs/FINDINGS.md](docs/FINDINGS.md). Release status: [RELEASE.md](RELEASE.md) (candidate `0.1.0-rc.1`, classified *experiment-with-product*).

We distinguish *hypotheses*, *user-observed behavior*, *automated reproducibility*, and *cross-engine portability*. A result in Chromium is not automatically a result in Firefox or WebKit. Every automated result is tied to an engine version in the [evidence ledger](evidence/README.md).

## Feature set

This table is the whole claim. Each row is shown by a scene of the [demo storyboard](demo/storyboard.json) and defended by gating tests; a CI test fails if this table and the storyboard name different scenes. The demo runs on Chromium at the [declared pin](.cohere/engines.json). What Firefox and WebKit do with the same probes is not claimed here: it is measured and reported per engine version in [docs/FINDINGS.md](docs/FINDINGS.md).

| Capability (zero JavaScript in the subject page) | Demo scenes |
|---|---|
| Subject pages are plain HTML and CSS; instrumentation lives only in the tests | `scene:zero-js-substrate` |
| Text length becomes input width and a CSS-decoded count, through a 1em-per-glyph probe font | `scene:metric-count` |
| A known word becomes a number through GSUB `liga` or `calt` substitution | `scene:token-liga`, `scene:token-calt` |
| Shaping is order sensitive: `^AB` and `^BA` produce different geometry and labels | `scene:context-order` |
| A radio button addresses one character of an unchanged string through `:has()` and a variable-font `ADDR` axis | `scene:radio-address` |
| A scroll timeline drives the same axis | `scene:scroll-address` |
| Container queries on anchor-sized boxes: five static cases, and the dynamic case behind [issue #2](https://github.com/cohereworks/form-state-observatory/issues/2) | `scene:canary-static`, `scene:canary-dynamic` |
| System-font text length and textarea row count are CSS-observable | `scene:live-text-length`, `scene:textarea-rows` |
| Bound: line identity is *not* observable; only (rows, longest line) | `scene:line-identity-bound` |
| Form-state scheduler v1: placement, single open editor, drafts and ready count, validity flag, channel select and filters, list view, native reset | `scene:scheduler-place`, `scene:scheduler-editor`, `scene:scheduler-drafts-count`, `scene:scheduler-validity`, `scene:scheduler-channels`, `scene:scheduler-list-view`, `scene:scheduler-reset` |
| Probe fonts are generated from source, byte-reproducibly when `SOURCE_DATE_EPOCH` is set | `scene:fonts-from-source` |
| Results are ledgered per engine version, and the findings table is generated from the ledger | `scene:engine-ledger`, `scene:findings-current` |

Not in the demo, so not claimed: ligature tokens typed key by key (they do not form in Chromium), pointer access to the v2 probe inputs (the meter covers them), the anchor-fallback range and textarea oracles in `range-and-textarea.html` (they do not decode in the engines measured), `control-value()` (no measured engine parses it), persistence, submission, dynamic allocation of new items, and any cross-engine portability beyond what the ledger records.

## Experiments

| Path | Subject | Status |
|---|---|---|
| [`experiments/font-state/v2/`](experiments/font-state/v2/) | Metric, token (`liga`/`calt`), contextual, `ADDR` variable-font, and scroll-to-axis probes | Automated on three engines; promoted to regression assertions on Chromium |
| [`experiments/container-query/canary.html`](experiments/container-query/canary.html) | Static and dynamic anchored container-query invalidation matrix | Automated on three engines; engine-dependent, see findings |
| [`experiments/container-query/canary-fallback.html`](experiments/container-query/canary-fallback.html) | Static cases whose `anchor-size()` fallback disagrees with the anchored width (issue #2 reduction) | Non-gating observation on three engines |
| [`experiments/geometric-oracles/live-text.html`](experiments/geometric-oracles/live-text.html) | Editable text → intrinsic geometry → CSS readouts | Automated on three engines; promoted on Chromium |
| [`experiments/geometric-oracles/range-and-textarea.html`](experiments/geometric-oracles/range-and-textarea.html) | Anchor-fallback predicates for range value and textarea rows | Adverse: the readouts do not track; cause not isolated (open residue) |
| [`experiments/scheduler-spa/v1/`](experiments/scheduler-spa/v1/) | Small scheduling SPA whose presentation is driven only by form state | Automated on three engines; promoted on Chromium |
| [`experiments/font-state/v1/`](experiments/font-state/v1/) | Original human-tested probes, retained for provenance | User-reported results; kept unedited |

The subject pages are **zero-JavaScript**. JavaScript in Playwright and `diagnostics.html` is *test instrumentation only* and must not provide the implementation's state changes.

## Quick start

```sh
python -m pip install -r requirements.txt
export SOURCE_DATE_EPOCH=1760400000   # optional: byte-reproducible fonts
python experiments/font-state/v2/generate_fonts.py
cp -r experiments/font-state/v2/generated experiments/font-state/v1/generated
# Serve from the repository root so experiment URLs work:
python -m http.server 8765
```

Open `http://localhost:8765/experiments/scheduler-spa/v1/index.html`, or `experiments/font-state/v2/index.html` and the adjacent `diagnostics.html` (instrumentation). Font binaries under `generated/` are generated, never committed. The v1 HTML uses the same base fonts as v2, hence the copy.

## Tests and gates

```sh
python -m playwright install chromium firefox webkit
pytest -q tests --browser chromium     # or firefox, webkit
```

The suite starts its own local server if none is running on port 8765. Gate semantics are defined in [WORKPLAN.md](WORKPLAN.md):

- **Required on every engine:** page reachability, event-driven control mutation, font generation, ledger integrity, the findings up-to-date check, and the engine pin.
- **Promoted capabilities** (`@promoted` in `tests/test_capabilities.py`) and the demo storyboard replay gate on Chromium only. On Firefox and WebKit the same tests run as recorded, non-gating observations.
- **Research observations** (`@observation`, and everything in `tests/test_browser.py` beyond the baseline) never gate.

**A green workflow does not mean every hypothesis passed in every browser.** Unsupported and falsified results are recorded, kept distinct, and published in the findings.

## Demo

```sh
python demo/run_demo.py            # replays all scenes, records video, frames, captions, transcript
python demo/run_demo.py --no-video # fast replay, frames and transcript only
```

See [demo/README.md](demo/README.md). CI records the narrated demo on every run and uploads it with the Chromium evidence artifact.

## Engine versions and the evidence ledger

Findings depend on browser engine versions, which change. [`.cohere/engines.json`](.cohere/engines.json) is the one declared place for the Playwright and engine versions the findings are indexed to. The scheduled [Engine rerun](.github/workflows/engine-rerun.yml) workflow reruns every probe against the newest engines and appends the results to [`evidence/ledger/`](evidence/README.md); the generated section of the findings is rebuilt from the ledger and CI fails when it is stale. [docs/ENGINE-UPDATES.md](docs/ENGINE-UPDATES.md) describes moving the pin. The first frozen report is [docs/results/2026-10-14-browser-evidence.md](docs/results/2026-10-14-browser-evidence.md).

## Governance

Read [CHARTER.md](CHARTER.md), [WORKPLAN.md](WORKPLAN.md), and [COHERE governance](https://github.com/cohereworks/.github/blob/main/GOVERNANCE.md). Source-controlled plans, specifications, invariants, and evidence are authoritative; external trackers are mirrors. Ordinary project decisions can be taken by project participants within scope; security and administrative changes are separately governed.

Licensed under [MIT](LICENSE). Private vulnerability disclosure, if ever needed, is a separate process, not an observatory subproject.
