"""The in-repo evidence ledger is intact and the findings document reflects it."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import ledger  # noqa: E402


def run(*args):
    return subprocess.run([sys.executable, 'scripts/ledger.py', *args], cwd=ROOT, capture_output=True, text=True)


def test_ledger_verifies():
    result = run('verify')
    assert result.returncode == 0, result.stdout + result.stderr
    assert ledger.entry_files(), 'the ledger must hold at least one entry'


def test_findings_section_is_current():
    result = run('render', '--check')
    assert result.returncode == 0, result.stdout + result.stderr


def test_status_reports_every_declared_engine():
    result = run('status')
    assert result.returncode == 0, result.stdout + result.stderr
    pins = json.loads((ROOT / '.cohere' / 'engines.json').read_text(encoding='utf-8'))
    for engine, version in pins['engines'].items():
        assert f'{engine} {version}' in result.stdout


def test_unsupported_is_never_normalized_to_falsified():
    evidence = {'cases': {'scrollAddressResult': {'classification': 'inconclusive: prerequisite unsupported'},
                          'metric': {'classification': 'falsified'}}}
    outcomes = ledger.evidence_outcomes(evidence)
    assert outcomes['evidence/scrollAddress']['status'] == 'unsupported'
    assert outcomes['evidence/metricDecode']['status'] == 'falsified'
    assert outcomes['evidence/scrollProgress']['status'] == 'not captured'


def test_stale_query_with_live_geometry_is_partial_not_falsified():
    evidence = {'cases': {'dynamicContainerInvalidation': {'widthResponded': True, 'cssResponded': False}}}
    assert ledger.evidence_outcomes(evidence)['evidence/dynamicContainerQuery']['status'] == 'partial'


def test_editing_a_ledger_entry_is_detected(tmp_path, monkeypatch):
    entry = {'schema': ledger.ENTRY_SCHEMA, 'engine': 'chromium', 'engineVersion': '1.0', 'playwrightVersion': '1',
             'apparatus': {'hash': 'x'}, 'outcomes': {'cap/a': {'status': 'observed'}}}
    entry['outcomeDigest'] = ledger.outcome_digest(entry['outcomes'])
    folder = tmp_path / 'evidence' / 'ledger' / 'chromium' / '1.0'
    folder.mkdir(parents=True)
    path = folder / f'2026-01-01-{ledger.entry_key(entry)}.json'
    path.write_text(json.dumps(entry), encoding='utf-8')
    index = tmp_path / 'evidence' / 'ledger' / 'index.jsonl'
    index.write_text(json.dumps({'event': 'recorded', 'entry': path.relative_to(tmp_path).as_posix(),
                                 'outcomeDigest': entry['outcomeDigest'], 'engine': 'chromium',
                                 'engineVersion': '1.0'}) + '\n', encoding='utf-8')
    monkeypatch.setattr(ledger, 'ROOT', tmp_path)
    monkeypatch.setattr(ledger, 'LEDGER', tmp_path / 'evidence' / 'ledger')
    monkeypatch.setattr(ledger, 'INDEX', index)
    assert ledger.problems() == []
    entry['outcomes']['cap/a']['status'] = 'falsified'
    path.write_text(json.dumps(entry), encoding='utf-8')
    assert any('edited' in problem for problem in ledger.problems())


def _fake_artifacts(folder, label):
    folder.mkdir(parents=True)
    (folder / 'evidence.json').write_text(json.dumps({
        'browser': 'chromium', 'browserVersion': '1.0', 'playwrightVersion': '1', 'capturedAt': '2026-01-01T00:00:00Z',
        'apparatusHash': 'x', 'cases': {'contextOrder': {'classification': label}}}), encoding='utf-8')
    return folder


def test_rerun_with_same_result_reconfirms_and_a_changed_result_appends(tmp_path, monkeypatch):
    monkeypatch.setattr(ledger, 'ROOT', tmp_path)
    monkeypatch.setattr(ledger, 'LEDGER', tmp_path / 'evidence' / 'ledger')
    monkeypatch.setattr(ledger, 'INDEX', tmp_path / 'evidence' / 'ledger' / 'index.jsonl')
    same = _fake_artifacts(tmp_path / 'a', 'observed')
    changed = _fake_artifacts(tmp_path / 'b', 'falsified')
    ledger.add([same])
    first = ledger.entry_files()[0].read_bytes()
    ledger.add([same])
    assert len(ledger.entry_files()) == 1, 'an identical rerun must not create a second entry'
    ledger.add([changed])
    assert [line['event'] for line in ledger.index_lines()] == ['recorded', 'reconfirmed', 'recorded']
    assert len(ledger.entry_files()) == 2, 'a changed result is appended next to the old one'
    assert ledger.entry_files()[0].read_bytes() == first or ledger.entry_files()[1].read_bytes() == first, \
        'the earlier entry must be left byte-for-byte intact'
    assert ledger.problems() == []
