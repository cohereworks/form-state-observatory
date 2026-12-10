#!/usr/bin/env python3
"""Versioned evidence ledger, keyed by engine version. Standard library only.

  python3 scripts/ledger.py add artifacts/<engine>   # append one engine's run (or reconfirm it)
  python3 scripts/ledger.py verify                   # integrity of evidence/ledger
  python3 scripts/ledger.py status                   # declared pins vs. what the ledger holds
  python3 scripts/ledger.py render [--check]         # rebuild the generated section of docs/FINDINGS.md

Layout (append-only; see evidence/README.md):

  evidence/ledger/index.jsonl                               one line per recorded or reconfirmed run
  evidence/ledger/<engine>/<engineVersion>/<date>-<key>.json  one entry per distinct result

``key`` is content-derived from (engine, engine version, Playwright version,
apparatus hash, outcome digest). A rerun that reproduces an existing key adds
one ``reconfirmed`` line to the index instead of a duplicate entry, which is
what bounds storage.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / 'evidence' / 'ledger'
INDEX = LEDGER / 'index.jsonl'
PINS = ROOT / '.cohere' / 'engines.json'
FINDINGS = ROOT / 'docs' / 'FINDINGS.md'
BEGIN = '<!-- BEGIN GENERATED: evidence-ledger (python3 scripts/ledger.py render) -->'
END = '<!-- END GENERATED: evidence-ledger -->'
ENTRY_SCHEMA = 'cohere/evidence-ledger-entry@1'
ENGINES = ('chromium', 'firefox', 'webkit')
STATUSES = ('observed', 'falsified', 'unsupported', 'partial', 'error', 'not captured')
APPARATUS_GLOBS = ('experiments/**/*.html', 'experiments/**/generate_fonts.py',
                   'tests/conftest.py', 'tests/test_browser.py', 'tests/test_capabilities.py')
SAFE = re.compile(r'^[A-Za-z0-9._-]+$')

# Row order and titles for the generated findings table. Unknown ids are
# still rendered (by id) so a new probe can never be silently dropped.
PROBES = [
    ('cap/test_subject_pages_are_zero_javascript[/experiments/font-state/v2/index.html]', 'Zero JavaScript: `font-state/v2/index.html`'),
    ('cap/test_subject_pages_are_zero_javascript[/experiments/font-state/v1/index.html]', 'Zero JavaScript: `font-state/v1/index.html`'),
    ('cap/test_subject_pages_are_zero_javascript[/experiments/container-query/canary.html]', 'Zero JavaScript: `container-query/canary.html`'),
    ('cap/test_subject_pages_are_zero_javascript[/experiments/container-query/canary-fallback.html]', 'Zero JavaScript: `container-query/canary-fallback.html`'),
    ('cap/test_subject_pages_are_zero_javascript[/experiments/geometric-oracles/live-text.html]', 'Zero JavaScript: `geometric-oracles/live-text.html`'),
    ('cap/test_subject_pages_are_zero_javascript[/experiments/geometric-oracles/range-and-textarea.html]', 'Zero JavaScript: `geometric-oracles/range-and-textarea.html`'),
    ('cap/test_subject_pages_are_zero_javascript[/experiments/scheduler-spa/v1/index.html]', 'Zero JavaScript: `scheduler-spa/v1/index.html`'),
    ('cap/test_meter_labels_decode_at_initial_load', 'CSS labels correct at initial load, before any edit'),
    ('cap/test_metric_width_tracks_character_count', 'Text length → input width (1em-per-glyph font)'),
    ('cap/test_metric_label_decodes_character_count', 'Text length → CSS label (anchor-size + container query)'),
    ('cap/test_token_shapes_to_numeric_width[liga]', 'Known token (value set in one piece) → numeric width, `liga`'),
    ('cap/test_token_shapes_to_numeric_width[calt]', 'Known token (value set in one piece) → numeric width, `calt`'),
    ('cap/test_token_label_decodes_name[liga]', 'Known token → CSS label, `liga`'),
    ('cap/test_token_label_decodes_name[calt]', 'Known token → CSS label, `calt`'),
    ('cap/test_token_typed_key_by_key_shapes_to_numeric_width[liga]', 'Token typed key by key → numeric width, `liga`'),
    ('cap/test_token_typed_key_by_key_shapes_to_numeric_width[calt]', 'Token typed key by key → numeric width, `calt`'),
    ('cap/test_typed_keystrokes_drive_metric_and_context_geometry', 'Typed key by key: metric and contextual geometry'),
    ('cap/test_v2_probe_inputs_are_pointer_reachable', 'v2 probe inputs reachable by pointer (not covered by meter)'),
    ('cap/test_context_shaping_is_order_sensitive', 'Order-sensitive contextual shaping → width'),
    ('cap/test_context_label_decodes_order', 'Order-sensitive shaping → CSS label'),
    ('cap/test_radio_selects_variable_font_address', 'Radio → `:has()` → `ADDR` axis → width'),
    ('cap/test_address_label_decodes_selected_character', 'Radio-addressed character → CSS label'),
    ('cap/test_scroll_timeline_drives_progress', 'Scroll timeline → progress bar (`timeline-scope`)'),
    ('cap/test_scroll_drives_font_axis_address', 'Scroll timeline → `ADDR` axis → width'),
    ('cap/test_legacy_scroll_font_size_composition', 'Legacy v1 scroll × font-size composition'),
    ('cap/test_static_container_queries_match', 'Static anchored container queries (5 cases)'),
    ('cap/test_dynamic_anchor_sized_container_query_invalidates', 'Dynamic input → anchor-size → container query (issue #2)'),
    ('cap/test_container_query_uses_anchored_width_not_fallback', 'Static query uses anchored width, not the `anchor-size()` fallback (font-free cases)'),
    ('cap/test_container_query_follows_unedited_input_anchor', 'Static query follows an unedited input anchor'),
    ('cap/test_live_text_length_readout', 'System-font text length → CSS label'),
    ('cap/test_textarea_row_count_readout', 'Textarea row count → CSS label'),
    ('cap/test_textarea_line_identity_is_not_observable', 'Null result holds: line identity not observable'),
    ('cap/test_control_value_function_is_parsed', '`control-value()` is parsed'),
    ('cap/test_range_thumb_anchor_oracle_decodes_value', 'Range thumb anchor oracle decodes value'),
    ('cap/test_textarea_anchored_fallback_oracle_decodes_rows', 'Textarea `anchored()` fallback oracle decodes rows'),
    ('cap/test_scheduler_day_and_time_radios_place_card', 'Scheduler: day/time radios place a card'),
    ('cap/test_scheduler_selection_opens_exactly_one_editor', 'Scheduler: one editor open at a time'),
    ('cap/test_scheduler_unscheduled_post_moves_to_drafts_and_count_drops', 'Scheduler: drafts row and ready count'),
    ('cap/test_scheduler_empty_text_is_flagged_and_not_counted', 'Scheduler: empty text flagged, not counted'),
    ('cap/test_scheduler_channel_select_relabels_and_filter_hides', 'Scheduler: channel select and filters'),
    ('cap/test_scheduler_list_view_orders_by_day_and_time', 'Scheduler: list view ordering'),
    ('cap/test_scheduler_reset_restores_default_week', 'Scheduler: native reset restores defaults'),
    ('evidence/metricWidthChange', 'Evidence capture: metric width change'),
    ('evidence/metricDecode', 'Evidence capture: metric label'),
    ('evidence/tokenLiga', 'Evidence capture: token shaping and label, `liga`'),
    ('evidence/tokenCalt', 'Evidence capture: token shaping and label, `calt`'),
    ('evidence/contextOrder', 'Evidence capture: order-sensitive shaping'),
    ('evidence/manualAddress', 'Evidence capture: manual `ADDR` axis'),
    ('evidence/scrollProgress', 'Evidence capture: scroll timeline'),
    ('evidence/scrollAddress', 'Evidence capture: scroll-driven `ADDR`'),
    ('evidence/staticContainerQueries', 'Evidence capture: static container queries'),
    ('evidence/dynamicContainerQuery', 'Evidence capture: dynamic container-query invalidation'),
]


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def apparatus_hash() -> str:
    digest = hashlib.sha256()
    files = sorted({p for pattern in APPARATUS_GLOBS for p in ROOT.glob(pattern)
                    if p.is_file() and 'generated' not in p.parts})
    for path in files:
        digest.update(path.relative_to(ROOT).as_posix().encode() + b'\0' + path.read_bytes() + b'\0')
    return digest.hexdigest()


# ------------------------------------------------------------ normalization

def _classification(text) -> str:
    if not text:
        return 'not captured'
    if text.startswith('inconclusive'):
        return 'unsupported'
    return text if text in ('observed', 'falsified') else 'error'


def _token(cases, mode):
    values = list((cases.get('tokenAssessment', {}).get(mode) or {}).values())
    if not values:
        return {'status': 'not captured'}
    states = sorted({v.get('classification', '') for v in values})
    if states == ['observed: shaping and decoding']:
        return {'status': 'observed'}
    if all(s.startswith('inconclusive') for s in states):
        return {'status': 'unsupported', 'detail': states[0]}
    if all(v.get('widthMatch') for v in values):
        return {'status': 'partial', 'detail': 'shaping width observed; CSS label did not decode'}
    return {'status': 'falsified', 'detail': '; '.join(states)}


def evidence_outcomes(evidence: dict) -> dict:
    """Normalize the legacy evidence.json cases into ledger outcomes."""
    cases = evidence.get('cases') or {}
    out = {}
    for probe, case in (('metricWidthChange', 'metricWidthChange'), ('metricDecode', 'metric'),
                        ('contextOrder', 'contextOrder'), ('manualAddress', 'manualAddressResult'),
                        ('scrollProgress', 'scrollProgressResult'), ('scrollAddress', 'scrollAddressResult')):
        out[f'evidence/{probe}'] = {'status': _classification((cases.get(case) or {}).get('classification'))}
    out['evidence/tokenLiga'] = _token(cases, 'liga')
    out['evidence/tokenCalt'] = _token(cases, 'calt')
    probes = (cases.get('containerQueryCanary') or {}).get('probes') or {}
    if not probes:
        out['evidence/staticContainerQueries'] = {'status': 'not captured'}
    else:
        bad = sorted(name for name, info in probes.items() if not info.get('matched'))
        out['evidence/staticContainerQueries'] = (
            {'status': 'falsified', 'detail': 'not matched: ' + ', '.join(bad)} if bad else {'status': 'observed'})
    dynamic = cases.get('dynamicContainerInvalidation')
    if not dynamic:
        out['evidence/dynamicContainerQuery'] = {'status': 'not captured'}
    elif dynamic.get('widthResponded') and dynamic.get('cssResponded'):
        out['evidence/dynamicContainerQuery'] = {'status': 'observed'}
    elif dynamic.get('widthResponded'):
        out['evidence/dynamicContainerQuery'] = {
            'status': 'partial', 'detail': 'anchored width responded; container query stayed stale'}
    else:
        out['evidence/dynamicContainerQuery'] = {'status': 'falsified', 'detail': 'anchored width did not respond'}
    return out


def capability_outcomes(capabilities: dict) -> dict:
    out = {}
    for nodeid, result in (capabilities.get('results') or {}).items():
        name = nodeid.split('::', 1)[1]
        item = {'status': result.get('outcome', 'not captured'), 'kind': result.get('kind'),
                'gating': bool(result.get('gating'))}
        if result.get('detail'):
            item['detail'] = result['detail']
        out[f'cap/{name}'] = item
    return out


def outcome_digest(outcomes: dict) -> str:
    return sha(canonical({probe: item['status'] for probe, item in outcomes.items()}))


def entry_key(entry: dict) -> str:
    return sha(canonical([entry['engine'], entry['engineVersion'], entry['playwrightVersion'],
                          entry['apparatus']['hash'], entry['outcomeDigest']]))[:12]


# ------------------------------------------------------------ ledger I/O

def index_lines() -> list[dict]:
    if not INDEX.is_file():
        return []
    return [json.loads(line) for line in INDEX.read_text(encoding='utf-8').splitlines() if line.strip()]


def entry_files() -> list[Path]:
    return sorted(p for p in LEDGER.glob('*/*/*.json'))


def build_entry(artifact_dir: Path) -> dict:
    evidence = read_json(artifact_dir / 'evidence.json')
    if evidence.get('fatal'):
        raise SystemExit(f'{artifact_dir}: evidence records a fatal {evidence["fatal"].get("stage")}; not ledgered')
    capabilities_path = artifact_dir / 'capabilities.json'
    capabilities = read_json(capabilities_path) if capabilities_path.is_file() else {}
    engine, version = evidence.get('browser'), evidence.get('browserVersion')
    if engine not in ENGINES or not version or not SAFE.match(version):
        raise SystemExit(f'{artifact_dir}: unusable engine/version {engine!r} {version!r}')
    outcomes = evidence_outcomes(evidence)
    outcomes.update(capability_outcomes(capabilities))
    env = os.environ
    entry = {
        'schema': ENTRY_SCHEMA,
        'engine': engine,
        'engineVersion': version,
        'playwrightVersion': evidence.get('playwrightVersion') or capabilities.get('playwrightVersion'),
        'capturedAt': evidence.get('capturedAt'),
        'operatingSystem': evidence.get('operatingSystem'),
        'userAgent': (evidence.get('runtime') or {}).get('userAgent'),
        'supports': (evidence.get('runtime') or {}).get('supports'),
        'source': {
            'commit': evidence.get('sourceCommit') or env.get('GITHUB_SHA'),
            'repository': env.get('GITHUB_REPOSITORY'),
            'workflow': env.get('GITHUB_WORKFLOW'),
            'event': env.get('GITHUB_EVENT_NAME'),
            'ref': env.get('GITHUB_REF'),
            'runId': env.get('GITHUB_RUN_ID'),
            'runAttempt': env.get('GITHUB_RUN_ATTEMPT'),
        },
        'apparatus': {'hash': evidence.get('apparatusHash') or apparatus_hash(), 'fontAssets': evidence.get('assets') or {}},
        'outcomes': dict(sorted(outcomes.items())),
        'measurements': {
            'evidenceCases': evidence.get('cases') or {},
            'capabilities': {nodeid: result['measurements']
                             for nodeid, result in sorted((capabilities.get('results') or {}).items())
                             if result.get('measurements')},
        },
        'screenshots': {p.name: sha(p.read_bytes()) for p in sorted(artifact_dir.glob('*.png'))},
        'consoleErrors': evidence.get('consoleErrors') or [],
    }
    if not entry['capturedAt'] or not re.match(r'^\d{4}-\d{2}-\d{2}T', entry['capturedAt']):
        raise SystemExit(f'{artifact_dir}: evidence has no capturedAt timestamp')
    entry['outcomeDigest'] = outcome_digest(entry['outcomes'])
    return entry


def add(artifact_dirs: list[Path]) -> int:
    LEDGER.mkdir(parents=True, exist_ok=True)
    for artifact_dir in artifact_dirs:
        entry = build_entry(artifact_dir)
        key = entry_key(entry)
        folder = LEDGER / entry['engine'] / entry['engineVersion']
        existing = sorted(folder.glob(f'*-{key}.json')) if folder.is_dir() else []
        if existing:
            path, event = existing[0], 'reconfirmed'
        else:
            folder.mkdir(parents=True, exist_ok=True)
            path, event = folder / f'{entry["capturedAt"][:10]}-{key}.json', 'recorded'
            path.write_text(json.dumps(entry, indent=2, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
        line = {'at': entry['capturedAt'], 'event': event, 'engine': entry['engine'],
                'engineVersion': entry['engineVersion'], 'playwrightVersion': entry['playwrightVersion'],
                'key': key, 'entry': path.relative_to(ROOT).as_posix(), 'outcomeDigest': entry['outcomeDigest'],
                'commit': entry['source']['commit'], 'runId': entry['source']['runId'],
                'runAttempt': entry['source']['runAttempt'], 'trigger': entry['source']['event']}
        with INDEX.open('a', encoding='utf-8') as handle:
            handle.write(json.dumps(line, sort_keys=True) + '\n')
        print(f'ledger: {event} {entry["engine"]} {entry["engineVersion"]} -> {line["entry"]}')
    return 0


def problems() -> list[str]:
    found = []
    lines = index_lines()
    referenced = set()
    recorded = set()
    for number, line in enumerate(lines, 1):
        where = f'index.jsonl line {number}'
        if line.get('event') not in ('recorded', 'reconfirmed', 'transcribed'):
            found.append(f'{where}: unknown event {line.get("event")!r}')
        path = ROOT / str(line.get('entry'))
        referenced.add(path)
        if not path.is_file():
            found.append(f'{where}: entry {line.get("entry")} is missing')
            continue
        if line['event'] != 'reconfirmed':
            if path in recorded:
                found.append(f'{where}: entry {line["entry"]} recorded twice')
            recorded.add(path)
        elif path not in recorded:
            found.append(f'{where}: reconfirms {line["entry"]} before it was recorded')
        entry = read_json(path)
        if entry.get('outcomeDigest') != line.get('outcomeDigest'):
            found.append(f'{where}: outcome digest differs from {line["entry"]}')
    for path in entry_files():
        rel = path.relative_to(ROOT).as_posix()
        if path not in referenced:
            found.append(f'{rel}: not referenced by index.jsonl')
        entry = read_json(path)
        if entry.get('schema') != ENTRY_SCHEMA:
            found.append(f'{rel}: schema is {entry.get("schema")!r}')
            continue
        if (entry['engine'], entry['engineVersion']) != (path.parts[-3], path.parts[-2]):
            found.append(f'{rel}: stored under the wrong engine/version directory')
        for probe, item in entry['outcomes'].items():
            if item.get('status') not in STATUSES:
                found.append(f'{rel}: {probe} has unknown status {item.get("status")!r}')
        if outcome_digest(entry['outcomes']) != entry['outcomeDigest']:
            found.append(f'{rel}: outcomes do not match outcomeDigest (entry was edited)')
        if not path.name.endswith(f'-{entry_key(entry)}.json'):
            found.append(f'{rel}: file name does not match content key {entry_key(entry)} (entry was edited)')
    return found


def verify() -> int:
    found = problems()
    for item in found:
        print(f'ledger problem: {item}')
    if found:
        return 1
    lines = index_lines()
    print(f'ledger ok: {len(entry_files())} entries, {len(lines)} index lines, '
          f'{sum(1 for l in lines if l["event"] == "reconfirmed")} reconfirmations')
    return 0


# ------------------------------------------------------------ views

def columns() -> list[tuple[str, str, dict, list[dict]]]:
    """(engine, version, latest entry, index lines) in engine order, then order of first appearance."""
    lines = index_lines()
    result = []
    for engine in ENGINES:
        versions = []
        for line in lines:
            if line['engine'] == engine and line['engineVersion'] not in versions:
                versions.append(line['engineVersion'])
        for version in versions:
            mine = [l for l in lines if l['engine'] == engine and l['engineVersion'] == version]
            latest = [l for l in mine if l['event'] != 'reconfirmed'][-1]
            result.append((engine, version, read_json(ROOT / latest['entry']), mine))
    return result


def entries() -> list[tuple[dict, dict, int]]:
    """Every distinct entry in index order: (index line, entry, number of runs that produced it)."""
    lines = index_lines()
    return [(line, read_json(ROOT / line['entry']), sum(1 for other in lines if other['entry'] == line['entry']))
            for line in lines if line['event'] != 'reconfirmed']


def status(require_current: bool) -> int:
    pins = read_json(PINS)
    cols = columns()
    print(f'declared pin ({pins["declaredAt"]}): Playwright {pins["playwright"]}; gating engines: '
          + ', '.join(pins['gatingEngines']))
    missing = []
    for engine in ENGINES:
        declared = pins['engines'][engine]
        held = [(v, entry, lines) for e, v, entry, lines in cols if e == engine]
        match = [h for h in held if h[0] == declared and h[1].get('provenance') is None]
        if match:
            _, entry, lines = match[-1]
            counts = {s: sum(1 for i in entry['outcomes'].values() if i['status'] == s) for s in STATUSES}
            summary = ', '.join(f'{n} {s}' for s, n in counts.items() if n)
            print(f'  {engine} {declared}: ledgered, {len(lines)} index line(s), last {lines[-1]["at"][:10]}: {summary}')
        else:
            missing.append(engine)
            print(f'  {engine} {declared}: NOT in the ledger (versions held: '
                  + (', '.join(h[0] for h in held) or 'none') + ')')
    if missing and require_current:
        print('status: the declared pin is not fully ledgered; run the Engine rerun workflow')
        return 1
    return 0


def cell(item) -> str:
    if item is None:
        return 'not captured'
    text = item['status']
    if item.get('kind') == 'observation' and text == 'observed':
        text = 'observed (not promoted)'
    return f'**{text}**' if item['status'] in ('falsified', 'partial', 'error') else text


def render_section() -> str:
    cols = columns()
    out = [BEGIN, '',
           'This section is generated from `evidence/ledger/`. Do not edit it by hand; CI fails if it is stale.',
           '']
    if not cols:
        return '\n'.join(out + ['The ledger is empty.', '', END])
    shown = []
    for engine in ENGINES:
        mine = [c for c in cols if c[0] == engine]
        shown += mine[-2:]
    out += ['### Outcome per engine version', '',
            'Columns are the two most recent ledgered versions of each engine. `unsupported` means a '
            'prerequisite feature was absent or a precondition of the probe was not met, so the '
            'hypothesis was not tested; it is never counted as '
            '`falsified`. `partial` means the geometry responded but a downstream CSS readout did not. '
            '`not captured` means that probe did not exist or did not run for that entry.', '']
    out.append('| Probe | ' + ' | '.join(f'{e} {v}' for e, v, _, _ in shown) + ' |')
    out.append('|---|' + '---|' * len(shown))
    known = [probe for probe, _ in PROBES]
    titles = dict(PROBES)
    extra = sorted({probe for _, _, entry, _ in cols for probe in entry['outcomes']} - set(known))
    for probe in known + extra:
        if not any(probe in entry['outcomes'] for _, _, entry, _ in shown):
            continue
        out.append(f'| {titles.get(probe, "`" + probe + "`")} | '
                   + ' | '.join(cell(entry['outcomes'].get(probe)) for _, _, entry, _ in shown) + ' |')
    out += ['', '### Non-observed outcomes, with detail', '']
    any_detail = False
    for engine, version, entry, _ in shown:
        for probe in known + extra:
            item = entry['outcomes'].get(probe)
            if item and item['status'] != 'observed':
                any_detail = True
                detail = re.sub(r'\s+', ' ', item.get('detail', 'no detail recorded')).replace('|', '\\|')
                out.append(f'- {engine} {version}, {titles.get(probe, probe)}: {item["status"]}. `{detail[:300]}`')
    if not any_detail:
        out.append('None.')
    out += ['', '### Drift between consecutive ledger entries of the same engine', '']
    history = entries()
    drift = False
    for engine in ENGINES:
        mine = [h for h in history if h[0]['engine'] == engine]
        for (old_line, old, _), (new_line, new, _) in zip(mine, mine[1:]):
            for probe in known + extra:
                a, b = old['outcomes'].get(probe), new['outcomes'].get(probe)
                if a and b and a['status'] != b['status']:
                    drift = True
                    out.append(f'- {engine} {old_line["engineVersion"]} ({old_line["at"][:10]}) → '
                               f'{new_line["engineVersion"]} ({new_line["at"][:10]}), '
                               f'{titles.get(probe, probe)}: {a["status"]} → {b["status"]}')
    if not drift:
        out.append('No probe present in two consecutive entries of an engine changed status.')
    out += ['', '### Ledger entries', '',
            '| Engine | Version | Playwright | Entry | Captured | Runs | Source |', '|---|---|---|---|---|---|---|']
    for line, entry, runs in history:
        source = entry.get('provenance') or (
            f'run {entry["source"]["runId"]}, commit `{(entry["source"]["commit"] or "unknown")[:7]}`')
        out.append(f'| {line["engine"]} | {line["engineVersion"]} | {entry.get("playwrightVersion") or "not recorded"} | '
                   f'[`{Path(line["entry"]).name}`](../{line["entry"]}) | {line["at"][:10]} | {runs} | {source} |')
    out += ['', END]
    return '\n'.join(out)


def render(check: bool) -> int:
    text = FINDINGS.read_text(encoding='utf-8')
    if BEGIN not in text or END not in text:
        print(f'{FINDINGS.relative_to(ROOT)}: generated-section markers are missing')
        return 1
    head, rest = text.split(BEGIN, 1)
    tail = rest.split(END, 1)[1]
    updated = head + render_section() + tail
    if updated == text:
        print('findings: generated ledger section is up to date')
        return 0
    if check:
        print('findings: generated ledger section is STALE; run python3 scripts/ledger.py render')
        return 1
    FINDINGS.write_text(updated, encoding='utf-8')
    print('findings: generated ledger section rewritten')
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    add_parser = sub.add_parser('add')
    add_parser.add_argument('artifact_dirs', nargs='+', type=Path)
    sub.add_parser('verify')
    status_parser = sub.add_parser('status')
    status_parser.add_argument('--require-current', action='store_true')
    render_parser = sub.add_parser('render')
    render_parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.command == 'add':
        return add(args.artifact_dirs)
    if args.command == 'verify':
        return verify()
    if args.command == 'status':
        return status(args.require_current)
    return render(args.check)


if __name__ == '__main__':
    sys.exit(main())
