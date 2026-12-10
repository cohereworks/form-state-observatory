# When the browsers move on

Every finding in this repository is indexed to a browser engine version. This is the procedure for keeping the findings true as those versions change.

## The one declared place

[`.cohere/engines.json`](../.cohere/engines.json) names the Playwright version and the Chromium, Firefox, and WebKit versions it bundles, plus the engines on which promoted capabilities gate. `requirements.txt` mirrors the Playwright pin because pip cannot read JSON; `tests/test_pins.py` fails if the two differ, and in CI it fails if the launched engine is not the declared one.

## What happens without anyone doing anything

The [Engine rerun](../.github/workflows/engine-rerun.yml) workflow runs weekly and on manual dispatch. It installs the newest Playwright (or the version given as input), runs every probe on all three engines, and appends the results to [`evidence/ledger/`](../evidence/README.md):

- same engine versions and same outcomes: one `reconfirmed` line per engine;
- new engine version or changed outcomes: a new entry, and the generated section of [FINDINGS.md](FINDINGS.md) gains a column and, if a probe changed status, a line under *Drift*.

A red rerun is a drift signal, not a broken build: a promoted capability no longer holds on the newest Chromium, or a probe errored. The evidence is ledgered either way. Ordinary CI is unaffected because it stays on the declared pin.

## Moving the pin (a normal pull request)

1. Read the *Drift* list in `docs/FINDINGS.md` for the versions you are moving to.
2. Edit `.cohere/engines.json` (Playwright version, the three engine versions, `declaredAt`) and the mirrored line in `requirements.txt`. The engine versions for a Playwright release are in its `browsers.json`; CI tells you if you got one wrong.
3. Push. If a promoted test now fails on Chromium, the finding changed: fix the hand-written sections of `docs/FINDINGS.md`, and either demote the capability (`@observation`, remove its demo scene and README row) or fix the experiment in a new version directory. Do not edit ledger entries.
4. `python3 scripts/ledger.py status --require-current` must pass before a release tag: the declared pin has to be in the ledger. If it is not, dispatch *Engine rerun* on `main` with the pinned version, or apply the `ledger-update` artifact of a CI run.

## What is not automated

The hand-written interpretation in `docs/FINDINGS.md` (sections 1 to 5) is not regenerated. The generated section is the authority for per-version outcomes; when it contradicts the prose, the prose is stale and must be corrected in the pin-move pull request.
