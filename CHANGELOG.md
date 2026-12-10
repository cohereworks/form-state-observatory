# Changelog

All notable changes to this project are recorded here. Versions follow [Semantic Versioning](https://semver.org/); the version is in `VERSION` and `.cohere/release.json`.

## 0.1.0-rc.1 (2026-12-10)

First release candidate. Classified *experiment-with-product*. See [RELEASE.md](RELEASE.md).

### Added

- **Form-state scheduler v1** (`experiments/scheduler-spa/v1/`): a zero-JavaScript scheduling page driven only by form state, with its scope, assumptions, and bounds.
- **Per-capability tests** (`tests/test_capabilities.py`) with two markers that implement the work plan's gate semantics: `promoted` (gates on Chromium at the declared pin; recorded, non-gating observation on Firefox and WebKit) and `observation` (never gates).
- New measurements: tokens typed key by key, pointer reachability of the v2 inputs, system-font text length, textarea row count, the line-identity null result, the `anchored()` fallback oracles, the `control-value()` canary, labels at initial load, and a new canary page (`experiments/container-query/canary-fallback.html`) whose `anchor-size()` fallbacks disagree with the anchored widths.
- **Evidence ledger** (`evidence/ledger/`, `scripts/ledger.py`): append-only, content-keyed results per engine version, with integrity verification. Seeded with a labeled transcription of the 2026-10-14 report and with the first machine entries for Chromium 159.0.8154.6, Firefox 159.0, and WebKit 27.2.
- **Declared engine pins** (`.cohere/engines.json`), enforced in CI; `requirements.txt` now pins Playwright exactly.
- **Engine rerun workflow** (weekly and manual): reruns every probe on the newest engines and appends to the ledger from a main-only job; pull-request workflows remain read-only.
- **Findings** (`docs/FINDINGS.md`) with a section generated from the ledger and a CI check that it is current.
- **Demo**: `demo/storyboard.json` (22 scenes), `demo/run_demo.py` (video, frames, captions, transcript), and `tests/test_demo.py` (replay, defending-test, and README-agreement checks).
- **Release gate**: `scripts/license_gate.py`, `.cohere/release.json` (MIT and public delivery recorded as already decided), `.github/workflows/release.yml`.
- `docs/ENGINE-UPDATES.md`, `evidence/README.md`, `demo/README.md`, `RELEASE.md`, `VERSION`, this file.

### Changed

- CI runs all of `tests/` in one invocation per engine, adds a read-only static job and a ledger-update artifact, records the demo on Chromium, and sets `SOURCE_DATE_EPOCH` so probe fonts are byte-reproducible.
- `tests/test_browser.py` records capture time, Playwright version, and apparatus hash. Its assertions and classifications are unchanged.
- README: the feature table is now tied to demo scenes; the anchor-fallback oracle page is listed as adverse instead of spec-derived; "reproducibly generated" fonts is qualified.
- WORKPLAN: remaining items checked with their results; gate semantics paragraph unchanged, implementation documented; Open residue R1 to R12 added.

### Findings worth knowing before reading the rest

- The scheduler's seven behaviors were observed on all three engines at the pin.
- Ligature tokens typed key by key do not form in Chromium; they do in Firefox and WebKit.
- WebKit 27.2 evaluates container queries on `anchor-size()` boxes as if the width were the fallback argument, also at initial load; issue #2 is narrower and more static than it was thought to be.
- Firefox 159 supports the scroll-timeline probes that Firefox 157 lacked.
- The raw artifacts of the 2026-10-14 runs had expired; only the written report survived.
