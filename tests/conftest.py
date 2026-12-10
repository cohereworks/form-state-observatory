"""Shared fixtures and the gating / non-gating outcome recorder.

Two markers carry the work plan's CI gate semantics:

* ``promoted``: a capability that passed reproducibility review. It gates on
  the engines listed in ``.cohere/engines.json`` ``gatingEngines`` and is a
  recorded, non-gating observation on every other engine.
* ``observation``: a research hypothesis. It never gates, on any engine.

Every marked test's outcome is written to
``artifacts/<browser>/capabilities.json`` so the evidence ledger can keep
observed, falsified, and unsupported results apart.
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = os.environ.get('PROBE_BASE_URL', 'http://127.0.0.1:8765')
PINS = json.loads((ROOT / '.cohere' / 'engines.json').read_text(encoding='utf-8'))
FONT_DIR = ROOT / 'experiments' / 'font-state' / 'v2' / 'generated'

_results = {}
_session = {}


def pytest_addoption(parser):
    parser.addoption('--browser', default='chromium', choices=['chromium', 'firefox', 'webkit'])


def pytest_configure(config):
    config.addinivalue_line('markers', 'promoted: capability regression; gates on gatingEngines only')
    config.addinivalue_line('markers', 'observation: research hypothesis; never gates')


@pytest.fixture(scope='session')
def browser_name(request):
    return request.config.getoption('--browser')


def _reachable(url):
    try:
        urllib.request.urlopen(url + '/README.md', timeout=1)
        return True
    except Exception:
        return False


@pytest.fixture(scope='session')
def base_url():
    """Serve the repository root unless a server is already running (CI starts one)."""
    if _reachable(BASE_URL):
        yield BASE_URL
        return
    port = int(BASE_URL.rsplit(':', 1)[1])
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1', port)) == 0:
            raise RuntimeError(f'port {port} is in use by something that does not serve this repository')
    proc = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'],
                            cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            if _reachable(BASE_URL):
                break
            time.sleep(0.25)
        else:
            raise RuntimeError('local http.server did not become ready')
        yield BASE_URL
    finally:
        proc.terminate()


@pytest.fixture(scope='session')
def fonts():
    if not (FONT_DIR / 'ProbeMetric.woff2').is_file():
        pytest.fail('Probe fonts are missing. Run: python experiments/font-state/v2/generate_fonts.py')
    return FONT_DIR


@pytest.fixture(scope='session')
def browser(browser_name):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        instance = getattr(playwright, browser_name).launch(headless=True)
        _session['browserVersion'] = instance.version
        yield instance
        instance.close()


@pytest.fixture
def page(browser, base_url, fonts):
    context = browser.new_context(viewport={'width': 1365, 'height': 950}, device_scale_factor=1)
    page = context.new_page()
    yield page
    context.close()


@pytest.fixture
def record(request):
    """Attach measurements to this test's ledger record."""
    data = {}
    _results.setdefault(request.node.nodeid, {})['measurements'] = data
    return data


def _kind(item):
    if item.get_closest_marker('promoted'):
        return 'promoted'
    if item.get_closest_marker('observation'):
        return 'observation'
    return None


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    kind = _kind(item)
    if kind is None:
        return
    browser = item.config.getoption('--browser')
    gating = kind == 'promoted' and browser in PINS['gatingEngines']
    entry = _results.setdefault(item.nodeid, {})
    entry.update(kind=kind, gating=gating)
    if rep.when == 'teardown' or (rep.when == 'setup' and rep.passed):
        return
    if rep.passed:
        entry['outcome'] = 'observed'
        return
    if rep.skipped:
        reason = rep.longrepr[2] if isinstance(rep.longrepr, tuple) else str(rep.longrepr)
        entry['outcome'] = 'unsupported'
        entry['detail'] = reason.replace('Skipped: ', '')[:400]
        if gating:
            rep.outcome = 'failed'
            rep.longrepr = f'promoted capability reported unsupported on gating engine {browser}: {reason}'
        return
    is_assertion = call.excinfo is not None and call.excinfo.errisinstance(AssertionError)
    entry['outcome'] = 'falsified' if is_assertion and rep.when == 'call' else 'error'
    entry['detail'] = (call.excinfo.exconly() if call.excinfo else str(rep.longrepr))[:400]
    if not gating:
        rep.outcome = 'skipped'
        rep.wasxfail = f'non-gating {kind} on {browser}: {entry["outcome"]}'


def pytest_sessionfinish(session):
    if not _results:
        return
    browser = session.config.getoption('--browser')
    out = ROOT / 'artifacts' / browser
    out.mkdir(parents=True, exist_ok=True)
    from importlib import metadata
    try:
        playwright_version = metadata.version('playwright')
    except metadata.PackageNotFoundError:  # pragma: no cover
        playwright_version = None
    (out / 'capabilities.json').write_text(json.dumps({
        'schema': 'cohere/capability-results@1',
        'browser': browser,
        'browserVersion': _session.get('browserVersion'),
        'playwrightVersion': playwright_version,
        'results': _results,
    }, indent=2, sort_keys=True), encoding='utf-8')
