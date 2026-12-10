# Release status: 0.1.0-rc.1

Prepared 2026-12-10 on the rc1 working branch against the COHERE rc1 contract. Machine-readable form: [`.cohere/release.json`](.cohere/release.json).

## Classification: experiment-with-product

The repository is an experiment: a research question about form state as a zero-JavaScript UI substrate, answered in [docs/FINDINGS.md](docs/FINDINGS.md), with all code serving as apparatus. Its portable result (finite form state plus `:has()` drives presentation on all three measured engines) points at one product with a definable first version, which the work plan had already named: a small scheduling SPA with form-state-only presentation changes.

### Product V1 scope: the form-state scheduler

[`experiments/scheduler-spa/v1/`](experiments/scheduler-spa/v1/HISTORY.md) is that V1, built and measured in this round.

In scope, and shown in the demo: four posts on a five-day, two-band week; placement by day and time; one open editor; a drafts row; a ready count; a flag for empty text; channel labels and channel filters; a list view; reset. All of it without JavaScript.

Out of scope for V1, and stated on the page: adding posts beyond four, copying or validating post text beyond "not empty", conflict flagging, saving, publishing, accounts.

Assumptions made, none validated with users:

1. One person plans one work week; five days and two time bands are enough to judge the mechanism.
2. A fixed capacity of four is acceptable in a proof of concept.
3. "Scheduling" means arranging and reviewing. Publishing and storage belong behind an imperative boundary (script or server) that this experiment deliberately does not build.
4. Only capabilities that were observed on all three engines may be used in the product. The font-based text probes are therefore excluded, because decoding fails on WebKit and typed ligatures fail on Chromium.

## Stop condition: rc1 reached

All of contract section 2 holds, and only owner decisions remain.

| Requirement | Where it is met | How it was verified |
|---|---|---|
| 2a Demo threshold | [`demo/storyboard.json`](demo/storyboard.json) (22 scenes), [`demo/run_demo.py`](demo/run_demo.py), [`tests/test_demo.py`](tests/test_demo.py), README *Feature set* | Narrated video built locally (local Chromium 158) and by CI on Chromium 159 (in the `browser-evidence-chromium` artifact, 22 of 22 scenes ok). The regression test runs in ordinary CI on all three engines and gates on Chromium |
| 2b Research write-up | [docs/FINDINGS.md](docs/FINDINGS.md), linked from the README | Outcomes taken from CI ledger entries; adverse, null, and unsupported results are reported separately |
| 2c Closed bounds | [WORKPLAN.md](WORKPLAN.md): no unchecked box; *Open residue* R1 to R12, each with its next experiment | Read-through; issues #2 and #3 are R1 and R9/R10 |
| 2d Indexical dependencies | [`.cohere/engines.json`](.cohere/engines.json); [`engine-rerun.yml`](.github/workflows/engine-rerun.yml); [`evidence/ledger/`](evidence/README.md); generated section of FINDINGS with `ledger.py render --check` in CI | Pin enforced on all three engines in CI. Ledger entries were produced by CI's read-only ledger job in five runs and copied in unmodified, each checked to be a pure append. The scheduled workflow itself has not run (see *Not verified*) |
| 2e License and delivery gate | [`scripts/license_gate.py`](scripts/license_gate.py), [`.cohere/release.json`](.cohere/release.json), [`release.yml`](.github/workflows/release.yml) | `python3 scripts/license_gate.py` exits 0 with the recorded decisions and exits 1 against the kit's undecided `release.json` (both run locally). Ordinary CI runs it with `--warn` |

License and delivery were **recorded, not chosen**: the repository was already public (confirmed through the GitHub API on 2026-12-10) and already carried the MIT `LICENSE` file that the charter names.

## Owner decisions that remain

1. **Merge** the rc1 working branch into `main`.
2. **Tag** `v0.1.0-rc.1`, which starts the Release gate workflow.
3. **Accept or decline the write-capable scheduled job.** `engine-rerun.yml` gives one job `contents: write` so the ledger outlives artifact retention without a person in the loop. The charter treats security and administrative changes as separately governed, so this needs an explicit yes. If the answer is no, delete the *Commit the ledger update to main* step: the workflow then only uploads the `ledger-update` artifact (90 days) and someone applies it by hand. `main` had no branch protection when checked on 2026-12-10; if protection is added later, the push step fails loudly and the artifact remains.
4. **Confirm the recorded license and delivery** (MIT, public) are still what you want for this candidate.

## Strategic questions

These do not block rc1. They decide what the next round is.

1. **Where is the imperative boundary for the scheduler?**
   - *Stay zero-JavaScript, add a server round trip* (a plain form submission and server-rendered page): unlocks persistence and unlimited posts while keeping the research claim; the product becomes a server application.
   - *Allow a minimal script for storage only* (state stays in form controls, script serializes them): unlocks an installable single file; needs a charter amendment, because the charter rules out script as a hidden renderer and the line must be drawn precisely.
   - *Keep V1 as a demonstration and stop*: unlocks nothing new; the experiment stands as published.
2. **Should capabilities gate on Firefox and WebKit as well?**
   - *Yes, after N stable weekly reruns*: regressions in those engines fail CI instead of appearing in the next ledger entry; costs occasional red builds from engine updates.
   - *No, Chromium only*: CI stays quiet; cross-engine claims rest on the ledger alone.
3. **Should raw evidence (screenshots, traces, demo video) be kept permanently?**
   - *Release assets per tag*: durable and outside git history; needs a release-publishing step with a write token on tag pushes.
   - *Hashes only (current)*: bounded storage; the pictures behind a result are gone after 30 days.
4. **Report the WebKit behavior upstream now, or read the specifications first?** This round reduced issue #2 to a font-free static case: the container query follows the `anchor-size()` fallback instead of the anchored width (findings F4).
   - *Read the specifications first (R1)*: establishes whether it is a bug before anyone is told it is; slower.
   - *Report now with `canary-fallback.html`*: earlier engine feedback; risk of reporting permitted behavior.
   Either way, issue #2's title and description need updating by someone with issue access; this round was not allowed to comment on issues.
5. **Is the Chromium typed-ligature result (R2) worth a dedicated experiment?** It decides whether the font-based text probes can ever be shown to people typing, as opposed to tests filling.
   - *Yes*: unlocks a possible upstream report and a correct statement of when F2 applies.
   - *No*: the font probes stay a laboratory result, already labeled as such.

## What was run where

- **Locally** (Chromium 158.0.8127.88, Playwright 1.63.0, not the pinned build): the full test suite on Chromium, the demo recording with burned-in narration, the license gate in both states, the ledger pipeline end to end on local evidence, and one mutation check (breaking a scheduler rule fails the defending test and the storyboard scene).
- **In CI** (Playwright 1.65.3; Chromium 159.0.8154.6, Firefox 159.0, WebKit 27.2): the full suite on all three engines with the pin enforced, the demo recording on Chromium, and the read-only ledger update. Six runs on this branch before this file was last edited: 48651079757 failed on Chromium (three exact-pixel assertions, findings F9) and is not ledgered; 48652335977, 48654259072, 48655847637, 48657564903, and 48659268615 passed and are ledgered. The run for the commit that contains this sentence is reported in the hand-off, since a file cannot cite its own CI run.

## Not verified

- **`engine-rerun.yml` and `release.yml` have never run.** Both can only start from the default branch or a tag. Their shared pieces did run in ordinary CI: the full gate (`browser-evidence.yml`, which `release.yml` reuses) and the ledger update script (`scripts/ledger_update.sh`). The untested parts are the `pip install --upgrade playwright` step, the commit and push step, and reusable-workflow wiring.
- **Firefox and WebKit were never run locally**, only in CI.
- **The local Chromium (158.0.8127.88) is not the pinned build.** Pinned Chromium 159 results come from CI.
- **No human has operated any page in this round**, and no assistive technology was used.
- **Root causes** of the adverse results (findings F3, F4, F8, F9) are not established.
- **The 2026-10-14 ledger entries are transcriptions** of a written report; the raw data no longer exists.
