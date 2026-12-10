# Demo

[`storyboard.json`](storyboard.json) (`cohere/demo-storyboard@1`) is the narrated demo of the full feature set: 22 scenes, each with voice-over text, a deterministic action, an expectation, and the gating tests that defend it. What is not in the storyboard is not claimed by this project.

```sh
python experiments/font-state/v2/generate_fonts.py
python demo/run_demo.py             # about five minutes; writes demo/out/
python demo/run_demo.py --no-video  # about 30 seconds; frames and transcript only
```

`demo/out/` (not committed) then holds:

| File | Content |
|---|---|
| `demo-narrated.mp4` | the recording with the narration burned in below the picture (needs `ffmpeg` with libass) |
| `demo.webm` | the raw Playwright recording |
| `narration.srt`, `narration.vtt`, `narration.txt` | the voice-over text, timed to the recording |
| `frames/NN-<scene>.png` | one frame per scene, taken after its checks ran |
| `transcript.json` | per scene: narration, timing, every check with its actual value, command output |

The runner starts its own local server, replays on the storyboard's engine (Chromium), and exits 1 if any expectation fails. Browser scenes only type, check, select, click, scroll, and read computed style; the subject pages contain no JavaScript. Command scenes run a repository command and are shown as a terminal card.

There is no synthesized voice track: the narration is delivered as timed captions and as text for a human or text-to-speech voice-over.

`tests/test_demo.py` is the regression test. In CI it replays every scene (gating on Chromium, recorded but non-gating on Firefox and WebKit), fails if a scene has no defending test or a defending test is missing, non-gating, or not run by CI, and fails if the README feature table and the storyboard disagree. CI also records the video on every run and uploads it in the `browser-evidence-chromium` artifact under `artifacts/demo/`.

Two scenes insert a token "in one piece" (`paste` step) rather than typing it key by key. That is deliberate and is narrated: key-by-key typing of ligature tokens is an open adverse result (see `docs/FINDINGS.md`).
