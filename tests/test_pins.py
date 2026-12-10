"""The declared engine pins (.cohere/engines.json) are true, in one place.

ENGINE_PINS=enforce (ordinary CI): the Playwright build and the engine it
launches must equal the declaration. ENGINE_PINS=explore (the Engine rerun
workflow): a newer Playwright is installed on purpose, so only the mirror in
requirements.txt is checked. Unset (local): a mismatch is reported as a skip.
"""
import json
import os
import re
from importlib import metadata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PINS = json.loads((ROOT / '.cohere' / 'engines.json').read_text(encoding='utf-8'))
MODE = os.environ.get('ENGINE_PINS', '')


def test_requirements_mirror_the_declared_playwright_pin():
    text = (ROOT / 'requirements.txt').read_text(encoding='utf-8')
    pins = re.findall(r'^playwright==(\S+)$', text, flags=re.M)
    assert pins == [PINS['playwright']], 'requirements.txt must pin exactly the version in .cohere/engines.json'


def test_gating_engines_are_declared_engines():
    assert set(PINS['engines']) == {'chromium', 'firefox', 'webkit'}
    assert PINS['gatingEngines'] and set(PINS['gatingEngines']) <= set(PINS['engines'])


def test_launched_engine_matches_declared_pin(browser, browser_name):
    actual = (metadata.version('playwright'), browser.version)
    declared = (PINS['playwright'], PINS['engines'][browser_name])
    if MODE == 'explore':
        pytest.skip(f'exploring {browser_name} {actual[1]} with Playwright {actual[0]}; declared pin is {declared}')
    if actual != declared and MODE != 'enforce':
        pytest.skip(f'local {browser_name} is {actual}, not the declared pin {declared}; CI enforces the pin')
    assert actual == declared, 'update .cohere/engines.json and requirements.txt together (docs/ENGINE-UPDATES.md)'
