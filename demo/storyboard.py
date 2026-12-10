"""Storyboard loader, validator, and deterministic scene replayer.

Schema ``cohere/demo-storyboard@1``. A browser scene only actuates native
controls (type, check, select, click, scroll) and reads computed style; it
never implements the behavior it shows. Used by ``demo/run_demo.py`` (records
the narrated animation) and ``tests/test_demo.py`` (the CI regression test).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORYBOARD = ROOT / 'demo' / 'storyboard.json'
SCHEMA = 'cohere/demo-storyboard@1'
STEP_KINDS = {'fill', 'paste', 'check', 'uncheck', 'select', 'click', 'blur', 'scroll', 'wait'}


def load(path: Path = STORYBOARD) -> dict:
    return json.loads(path.read_text(encoding='utf-8'))


def validate(board: dict) -> list[str]:
    found = []
    if board.get('schema') != SCHEMA:
        found.append(f'schema must be {SCHEMA}')
    if not board.get('title'):
        found.append('title is missing')
    seen = set()
    for index, scene in enumerate(board.get('scenes') or []):
        where = f'scene {index} ({scene.get("id")})'
        if not scene.get('id') or scene['id'] in seen:
            found.append(f'{where}: id missing or duplicated')
        seen.add(scene.get('id'))
        if not (scene.get('narration') or '').strip():
            found.append(f'{where}: narration is empty')
        if not scene.get('defended_by'):
            found.append(f'{where}: no defending test')
        if not scene.get('expect'):
            found.append(f'{where}: expect is empty')
        action = scene.get('action') or {}
        if action.get('kind') == 'browser':
            if not str(action.get('url', '')).startswith('/'):
                found.append(f'{where}: browser action needs a root-relative url')
            for step in action.get('steps', []):
                if step.get('do') not in STEP_KINDS:
                    found.append(f'{where}: unknown step {step.get("do")!r}')
            if not isinstance(scene.get('expect'), list):
                found.append(f'{where}: browser expect must be a list of checks')
        elif action.get('kind') == 'command':
            if not action.get('argv'):
                found.append(f'{where}: command action needs argv')
        else:
            found.append(f'{where}: action.kind must be "command" or "browser"')
    if not seen:
        found.append('no scenes')
    return found


class Pace:
    """Timing for a replay. The test replays at full speed; the recorder slows down."""

    def __init__(self, step_ms: int = 0, type_delay_ms: int = 0, settle_ms: int = 150):
        self.step_ms, self.type_delay_ms, self.settle_ms = step_ms, type_delay_ms, settle_ms


def _do(page, step: dict, pace: Pace) -> None:
    kind, selector = step['do'], step.get('selector')
    if kind == 'fill':
        if pace.type_delay_ms:
            page.fill(selector, '')
            page.locator(selector).press_sequentially(step['value'], delay=pace.type_delay_ms)
        else:
            page.fill(selector, step['value'])
    elif kind == 'paste':  # the whole value arrives in one piece, as with a paste or autofill
        page.fill(selector, '')
        page.locator(selector).focus()
        page.keyboard.insert_text(step['value'])
    elif kind == 'check':
        page.check(selector)
    elif kind == 'uncheck':
        page.uncheck(selector)
    elif kind == 'select':
        page.select_option(selector, step['value'])
    elif kind == 'click':
        page.click(selector)
    elif kind == 'blur':
        page.locator(selector).evaluate('(el) => el.blur()')
    elif kind == 'scroll':
        page.locator(selector).evaluate(
            '(el, f) => { el.scrollLeft = (el.scrollWidth - el.clientWidth) * f }', step['fraction'])
        page.wait_for_timeout(350)
    elif kind == 'wait':
        page.wait_for_timeout(step['ms'])
    page.wait_for_timeout(pace.settle_ms + pace.step_ms)


def _check(page, check: dict) -> dict:
    if 'count' in check:
        actual = page.locator(check['count']).count()
        return {'check': check, 'actual': actual, 'ok': actual == check['equals']}
    selector = check['selector']
    if 'content' in check:
        actual = page.evaluate('([s, p]) => getComputedStyle(document.querySelector(s), p).content',
                               [selector, check.get('pseudo', '::before')]).strip('"')
        return {'check': check, 'actual': actual, 'ok': actual == check['content']}
    if 'style' in check:
        actual = page.evaluate('([s, p]) => getComputedStyle(document.querySelector(s))[p]', [selector, check['style']])
        return {'check': check, 'actual': actual, 'ok': actual == check['equals']}
    if 'width' in check:
        actual = page.evaluate('(s) => document.querySelector(s).getBoundingClientRect().width', selector)
        return {'check': check, 'actual': actual, 'ok': abs(actual - check['width']) <= check.get('tolerance', 2)}
    if 'value' in check:
        actual = page.input_value(selector)
        return {'check': check, 'actual': actual, 'ok': actual == check['value']}
    return {'check': check, 'actual': None, 'ok': False}


def run_browser_scene(scene: dict, page, base_url: str, pace: Pace | None = None) -> dict:
    pace = pace or Pace()
    action = scene['action']
    response = page.goto(base_url + action['url'], wait_until='load')
    for _ in range(2):  # flush layout so web fonts start loading, then wait for them
        page.evaluate('() => { void document.documentElement.offsetWidth; return document.fonts.ready.then(() => true) }')
    if action.get('focus'):
        page.locator(action['focus']).scroll_into_view_if_needed()
    page.wait_for_timeout(pace.settle_ms + pace.step_ms)
    for step in action.get('steps', []):
        _do(page, step, pace)
    if action.get('focus'):
        page.locator(action['focus']).scroll_into_view_if_needed()
    checks = [{'check': {'status': 200}, 'actual': response.status if response else None,
               'ok': bool(response and response.status == 200)}]
    checks += [_check(page, check) for check in scene['expect']]
    return {'id': scene['id'], 'kind': 'browser', 'ok': all(c['ok'] for c in checks), 'checks': checks}


def run_command_scene(scene: dict) -> dict:
    argv = [sys.executable if part == 'python3' else part for part in scene['action']['argv']]
    result = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, timeout=300)
    expect = scene['expect']
    checks = [{'check': {'exit': expect.get('exit', 0)}, 'actual': result.returncode,
               'ok': result.returncode == expect.get('exit', 0)}]
    for needle in expect.get('stdoutContains', []):
        checks.append({'check': {'stdoutContains': needle}, 'actual': needle in result.stdout,
                       'ok': needle in result.stdout})
    return {'id': scene['id'], 'kind': 'command', 'ok': all(c['ok'] for c in checks), 'checks': checks,
            'command': ' '.join(scene['action']['argv']), 'stdout': result.stdout, 'stderr': result.stderr}


def failures(result: dict) -> str:
    return '; '.join(f'{c["check"]} -> {c["actual"]!r}' for c in result['checks'] if not c['ok'])
