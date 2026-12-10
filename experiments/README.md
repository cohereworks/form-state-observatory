# Experiment archive

Experiments are versioned and generally independent. Each retains its zero-JS demonstration and, where necessary, a separately instrumented diagnostic harness. Do not edit frozen human-observed versions to simplify later testing; fork new versions instead.

- `geometric-oracles/`: range/textarea geometry and CSS state probes. `live-text.html` is measured; `range-and-textarea.html` does not decode in the engines measured (see `docs/FINDINGS.md`).
- `font-state/v1/`: original human-tested font geometry, ordered encoding, scroll composition.
- `font-state/v2/`: generated fonts and diagnostics, GSUB `liga`/`calt`, variable-font `ADDR`, scroll-driven addressing.
- `container-query/`: static and dynamic anchored container-query canaries (issue #2).
- `scheduler-spa/v1/`: a small scheduler whose presentation is driven only by form state; see its `HISTORY.md` for scope, assumptions, and bounds.

Human feedback is provisional evidence. CI test results provide engine/version/OS-scoped observations, not universal conclusions. The machine-readable report is the evidence unit; `evidence/ledger/` keeps it per engine version.
