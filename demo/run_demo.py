#!/usr/bin/env python3
"""Replay demo/storyboard.json and emit what a narrated animation is cut from.

  python demo/run_demo.py                 # video, frames, transcript, captions -> demo/out/
  python demo/run_demo.py --no-video      # frames and transcript only (fast)

Outputs (demo/out/ is not committed):
  transcript.json      per scene: narration, timing, every check and its actual value
  narration.srt/.vtt   the voice-over text, timed to the recording
  frames/NN-<id>.png   one frame per scene, taken after its expectations were checked
  demo.webm            the raw Playwright recording
  demo-narrated.mp4    the recording with the narration burned in (needs ffmpeg with libass)

Exit status is 1 if any scene's expectation fails. Requires the probe fonts
(python experiments/font-state/v2/generate_fonts.py) and Playwright's Chromium.
"""
from __future__ import annotations

import argparse
import html
import json
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import storyboard  # noqa: E402

ROOT = storyboard.ROOT
WORDS_PER_SECOND = 2.7

CARD = """<!doctype html><meta charset="utf-8"><title>Command scene</title>
<body style="margin:0;background:#111;color:#ddd;font:15px/1.45 ui-monospace,monospace;padding:28px">
<div style="color:#8c8;margin-bottom:12px">$ {command}</div><pre style="margin:0;white-space:pre-wrap">{output}</pre></body>"""


def serve() -> tuple[subprocess.Popen, str]:
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        port = probe.getsockname()[1]
    proc = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=ROOT,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(40):
        with socket.socket() as probe:
            if probe.connect_ex(('127.0.0.1', port)) == 0:
                return proc, f'http://127.0.0.1:{port}'
        time.sleep(0.25)
    proc.terminate()
    raise RuntimeError('local http.server did not become ready')


def stamp(seconds: float, sep: str) -> str:
    ms = int(round(seconds * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{sep}{ms % 1000:03d}'


def write_captions(out: Path, scenes: list[dict]) -> None:
    srt, vtt = [], ['WEBVTT', '']
    for number, scene in enumerate(scenes, 1):
        srt += [str(number), f'{stamp(scene["start"], ",")} --> {stamp(scene["end"], ",")}', scene['narration'], '']
        vtt += [f'{stamp(scene["start"], ".")} --> {stamp(scene["end"], ".")}', scene['narration'], '']
    (out / 'narration.srt').write_text('\n'.join(srt), encoding='utf-8')
    (out / 'narration.vtt').write_text('\n'.join(vtt), encoding='utf-8')


def burn_in(out: Path, height: int) -> str:
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        return 'skipped: ffmpeg not found'
    band = 150
    style = 'FontName=DejaVu Sans,FontSize=8,Alignment=2,MarginV=8,MarginL=12,MarginR=12,BorderStyle=1,Outline=0,Shadow=0'
    filters = (f'pad=iw:ih+{band}:0:0:color=0x111111,'
               f"subtitles=narration.srt:original_size=1280x{height + band}:force_style='{style}'")
    result = subprocess.run([ffmpeg, '-y', '-loglevel', 'error', '-i', 'demo.webm', '-vf', filters, '-c:v', 'libx264',
                             '-pix_fmt', 'yuv420p', '-crf', '30', '-preset', 'slow', '-r', '15', 'demo-narrated.mp4'],
                            cwd=out, capture_output=True, text=True)
    return 'built' if result.returncode == 0 else 'failed: ' + result.stderr.strip()[-400:]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--out', type=Path, default=ROOT / 'demo' / 'out')
    parser.add_argument('--no-video', action='store_true')
    parser.add_argument('--browser', default=None, help='default: the storyboard engine')
    args = parser.parse_args()

    board = storyboard.load()
    problems = storyboard.validate(board)
    if problems:
        print('\n'.join(problems))
        return 1
    out = args.out
    shutil.rmtree(out, ignore_errors=True)
    (out / 'frames').mkdir(parents=True)
    video = not args.no_video
    pace = storyboard.Pace(step_ms=650, type_delay_ms=70) if video else storyboard.Pace()
    engine = args.browser or board['engine']
    server, base_url = serve()
    scenes, ok = [], True
    from playwright.sync_api import sync_playwright
    try:
        with sync_playwright() as playwright:
            browser = getattr(playwright, engine).launch(headless=True)
            options = {'viewport': board['viewport'], 'device_scale_factor': 1}
            if video:
                options.update(record_video_dir=str(out / 'raw'), record_video_size=board['viewport'])
            context = browser.new_context(**options)
            page = context.new_page()
            origin = time.monotonic()
            for number, scene in enumerate(board['scenes'], 1):
                start = time.monotonic() - origin
                if scene['action']['kind'] == 'browser':
                    result = storyboard.run_browser_scene(scene, page, base_url, pace)
                else:
                    result = storyboard.run_command_scene(scene)
                    page.set_content(CARD.format(command=html.escape(result['command']),
                                                 output=html.escape(result['stdout'][-2500:])))
                page.screenshot(path=str(out / 'frames' / f'{number:02d}-{scene["id"]}.png'))
                if video:  # hold the final state for as long as the narration takes to read
                    spoken = len(scene['narration'].split()) / WORDS_PER_SECOND
                    remaining = start + spoken + 0.8 - (time.monotonic() - origin)
                    page.wait_for_timeout(max(600, int(remaining * 1000)))
                end = time.monotonic() - origin
                ok = ok and result['ok']
                scenes.append({'number': number, 'id': scene['id'], 'narration': scene['narration'],
                               'start': round(start, 2), 'end': round(end, 2), 'ok': result['ok'],
                               'defended_by': scene['defended_by'], 'checks': result['checks'],
                               **({'command': result['command'], 'stdout': result['stdout']}
                                  if result['kind'] == 'command' else {'url': scene['action']['url']})})
                print(f'{"ok  " if result["ok"] else "FAIL"} {number:02d} {scene["id"]}'
                      + ('' if result['ok'] else '  ' + storyboard.failures(result)))
            version = browser.version
            raw = page.video.path() if video else None
            context.close()
            browser.close()
            if raw:
                shutil.move(raw, out / 'demo.webm')
                shutil.rmtree(out / 'raw', ignore_errors=True)
    finally:
        server.terminate()
    write_captions(out, scenes)
    (out / 'narration.txt').write_text('\n\n'.join(f'[{s["id"]}] {s["narration"]}' for s in scenes) + '\n',
                                       encoding='utf-8')
    narrated = burn_in(out, board['viewport']['height']) if video else 'skipped: --no-video'
    (out / 'transcript.json').write_text(json.dumps({
        'schema': 'cohere/demo-transcript@1', 'title': board['title'], 'engine': engine, 'engineVersion': version,
        'ok': ok, 'narratedVideo': narrated, 'scenes': scenes}, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'{engine} {version}: {sum(s["ok"] for s in scenes)}/{len(scenes)} scenes ok; narrated video: {narrated}')
    print(f'output: {out}')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
