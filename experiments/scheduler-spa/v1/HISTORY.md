# Form-state scheduler v1

A small scheduling page whose every presentation change is a CSS projection of native form state. No script, no server round trip, no persistence. It is the work plan's "small social scheduling SPA with form-state-only presentation changes", built only from the primitives that the measurements support.

## What it does

| Behavior | State holder | CSS mechanism |
|---|---|---|
| A post sits in its day column and time band | day and time radio groups per post | `.card:where(:has(.day [value=…]:checked))` → `grid-column` / `grid-row` |
| Unscheduled posts fall into the drafts row | `Scheduled` checkbox | `.card:not(:has(.on:checked))` |
| Exactly one editor is open | one radio group across all posts | `.card:has(.sel:checked) .editor` |
| Empty post text is flagged and not counted | `required` text input | `:has(.text:invalid)` |
| Channel label; channel filters hide posts | `<select>`; three checkboxes | `:has(option[value=…]:checked)`; `.app:has(#show-…:not(:checked))` |
| Ready count "N of 4" | the same checkboxes and validity | general-sibling chains of qualifying cards before the status element |
| Week grid or agenda list | view radio group | `.app:has(#view-list:checked)` switches grid to flex and assigns `order` |
| Reset week | `<button type="reset">` | native form reset |

## Assumptions (stated, not validated with users)

1. A single person plans a single work week; five days and two time bands are enough to show the mechanism.
2. A fixed capacity of four posts is acceptable for a proof of concept.
3. "Scheduling" here means arranging and reviewing; publishing, accounts, and storage belong to a server or to script, outside this experiment.

## Bounds

- Capacity is fixed: CSS cannot allocate a fifth post.
- Post text is never copied anywhere: CSS cannot read a control's value. The font-state probes show a bounded workaround, which is not portable enough to use here.
- Nothing is saved or submitted. A reload restores the defaults.
- The ready count ignores channel filters, and it costs one selector per count value.
- Two posts in the same slot stack; they are not flagged as a conflict (that would need one rule per pair of posts per slot).
- List view changes visual order only. DOM, focus, and screen-reader order stay post 1 to 4. No assistive-technology testing has been done.

## Evidence

`tests/test_capabilities.py::test_scheduler_*` (promoted on Chromium, non-gating observations on Firefox and WebKit) and demo scenes `scheduler-*`. Per-engine outcomes are in the generated section of `docs/FINDINGS.md`.
