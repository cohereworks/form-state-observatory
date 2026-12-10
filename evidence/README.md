# Evidence ledger

Durable, in-repository record of what each browser engine version did with each probe. It exists because GitHub Actions artifacts expire after 30 days ([issue #3](https://github.com/cohereworks/form-state-observatory/issues/3)): on 2026-12-10 the raw artifacts of the 2026-10-14 runs were already gone, and only the hand-written report survived.

## Layout

```text
evidence/ledger/index.jsonl                                  one line per recorded, reconfirmed, or transcribed run
evidence/ledger/<engine>/<engineVersion>/<date>-<key>.json   one entry per distinct result
```

An entry (`cohere/evidence-ledger-entry@1`) holds: engine and version, Playwright version, operating system and user agent of the runner, `CSS.supports` results, source commit and workflow run, the apparatus hash (experiment pages, font generator, and tests), probe font hashes, the normalized outcome of every probe, the raw measurements, and SHA-256 hashes of the screenshots.

`key` is the first 12 hex digits of SHA-256 over (engine, engine version, Playwright version, apparatus hash, outcome digest). `outcomeDigest` is SHA-256 over the probe-to-status map.

## Rules

1. **Append only.** Entries are never edited or deleted. `python3 scripts/ledger.py verify` recomputes every digest and key, so an edited entry fails CI.
2. **Deduplicated.** A rerun that reproduces an existing key adds one `reconfirmed` line to `index.jsonl` and no new file. Storage therefore grows with the number of *distinct* results, plus one short line per engine per rerun.
3. **Sanitized results only.** The ledger stores JSON measurements and hashes. Screenshots, Playwright traces, and the demo recording stay in workflow artifacts (30 days); their loss does not affect the ledger. The runner's user agent and OS string are recorded; nothing about a person is.
4. **Statuses are kept apart.** `observed`, `falsified`, `unsupported` (a prerequisite feature was absent or a precondition of the probe was not met, so the hypothesis was not tested), `partial` (geometry responded, a downstream CSS readout did not), `error`, and `not captured`. `unsupported` is never folded into `falsified`.
5. **Pruning.** None is planned. If the ledger ever has to shrink, the removal must be a reviewed commit that also adds a line to `index.jsonl` naming what was removed and why; git history remains the audit log.
6. **Transcriptions are labeled.** Entries with a `provenance` field were transcribed from a frozen report, not produced by a run in this pipeline. Their apparatus hash and Playwright version are `not recorded`.

## How entries get here

| Path | Trigger | Token | What it does |
|---|---|---|---|
| `Browser evidence`, job *Ledger update (artifact only)* | every push and pull request | read-only | builds the update and uploads it as the `ledger-update` artifact; commits nothing |
| `Engine rerun`, job *Append to the in-repository ledger* | weekly schedule and manual dispatch, `main` only | `contents: write` | appends the update and pushes one commit touching only `evidence/ledger/` and `docs/FINDINGS.md` |

The write job was chosen over an artifact-only design because an artifact still expires, which is the problem issue #3 describes. It is safe on a public repository because the workflow has no `pull_request` or `push` trigger (fork code cannot reach it), the job that holds the token installs nothing and runs no browser, and it refuses to commit any path outside the two above. `tests/test_workflows.py` enforces these properties. A maintainer can also apply an artifact by hand: download `ledger-update`, then `git apply ledger-update.patch`.

## Reading it

```sh
python3 scripts/ledger.py status     # declared pins versus what the ledger holds
python3 scripts/ledger.py verify     # integrity
python3 scripts/ledger.py render     # rebuild the generated section of docs/FINDINGS.md
```
