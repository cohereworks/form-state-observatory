"""Demo storyboard regression test (rc1 contract, section 2a).

* every scene replays and its ``expect`` holds (gating on the demo engine;
  a recorded, non-gating observation on the other engines);
* every ``defended_by`` test exists, is a gating test, and is run by CI;
* a scene without a defending test fails;
* the README feature table and the storyboard name the same scenes.
"""
import ast
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'demo'))
import storyboard  # noqa: E402

BOARD = storyboard.load()
SCENES = BOARD['scenes']
PINS = json.loads((ROOT / '.cohere' / 'engines.json').read_text(encoding='utf-8'))
NON_GATING_MARKS = {'observation', 'skip', 'skipif', 'xfail'}
WORKFLOWS = [ROOT / '.github' / 'workflows' / 'browser-evidence.yml', ROOT / '.github' / 'workflows' / 'release.yml']


def test_storyboard_is_valid():
    assert storyboard.validate(BOARD) == []
    assert BOARD['engine'] in PINS['gatingEngines'], 'the demo engine must be a gating engine'


def _marks(function):
    names = set()
    for decorator in function.decorator_list:
        target = decorator.func if isinstance(decorator, ast.Call) else decorator
        names.add(target.attr if isinstance(target, ast.Attribute) else getattr(target, 'id', ''))
    return names


def _functions(path):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    return {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}


@pytest.mark.parametrize('scene', SCENES, ids=[s['id'] for s in SCENES])
def test_scene_is_defended_by_gating_tests(scene):
    assert scene['defended_by'], 'a scene with no defending test may not be shown'
    for test_id in scene['defended_by']:
        file_name, _, function_name = test_id.partition('::')
        path = ROOT / file_name
        assert path.is_file() and path.parent == ROOT / 'tests', f'{test_id}: not a test file in tests/'
        functions = _functions(path)
        assert function_name in functions, f'{test_id}: no such test'
        marks = _marks(functions[function_name])
        assert not (marks & NON_GATING_MARKS), f'{test_id}: is marked non-gating ({marks & NON_GATING_MARKS})'
        if scene['action']['kind'] == 'browser':
            assert 'promoted' in marks, f'{test_id}: browser scenes must be defended by a promoted test'


def test_ci_gate_runs_the_whole_test_directory():
    """Defending tests gate shipment only if CI runs them: all of tests/, with no advisory escape."""
    ci, release = (path.read_text(encoding='utf-8') for path in WORKFLOWS)
    assert re.search(r'pytest -q tests --browser', ci), 'browser-evidence.yml must run: pytest -q tests --browser ...'
    assert 'uses: ./.github/workflows/browser-evidence.yml' in release, 'release.yml must reuse the CI gate'
    assert re.search(r'owner-decisions:\s+needs: \[gates', release), 'owner decisions must come after the gates'
    for text in (ci, release):
        assert 'continue-on-error' not in text, 'the gate may not be made advisory'


def test_readme_feature_table_matches_storyboard():
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    section = readme.split('## Feature set', 1)[1].split('\n## ', 1)[0]
    claimed = set(re.findall(r'`scene:([a-z0-9-]+)`', section))
    shown = {scene['id'] for scene in SCENES}
    assert claimed == shown, f'README-only: {sorted(claimed - shown)}; storyboard-only: {sorted(shown - claimed)}'


@pytest.mark.parametrize('scene', SCENES, ids=[s['id'] for s in SCENES])
def test_scene_replays(scene, request, browser_name):
    if scene['action']['kind'] == 'command':
        result = storyboard.run_command_scene(scene)
        assert result['ok'], storyboard.failures(result) + '\n' + result['stdout'] + result['stderr']
        return
    browser = request.getfixturevalue('browser')
    base_url = request.getfixturevalue('base_url')
    request.getfixturevalue('fonts')
    context = browser.new_context(viewport=BOARD['viewport'], device_scale_factor=1)
    try:
        try:
            result = storyboard.run_browser_scene(scene, context.new_page(), base_url)
        except Exception as exc:  # actuation failed (for example, a control never became visible)
            result = {'ok': False, 'checks': [{'check': 'actuation', 'actual': str(exc)[:300], 'ok': False}]}
    finally:
        context.close()
    if not result['ok'] and browser_name not in PINS['gatingEngines']:
        pytest.xfail(f'non-gating storyboard observation on {browser_name}: {storyboard.failures(result)}')
    assert result['ok'], storyboard.failures(result)
