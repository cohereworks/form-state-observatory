"""One test per capability the project measures.

``promoted`` tests are regression assertions on the gating engine (Chromium at
the declared pin) and non-gating observations elsewhere. ``observation`` tests
never gate. Playwright only actuates native controls and reads computed style;
it never implements the effect being measured.
"""
import pytest

V2 = '/experiments/font-state/v2/index.html'
CANARY = '/experiments/container-query/canary.html'
CANARY_FALLBACK = '/experiments/container-query/canary-fallback.html'
LIVE_TEXT = '/experiments/geometric-oracles/live-text.html'
RANGE = '/experiments/geometric-oracles/range-and-textarea.html'
SCHEDULER = '/experiments/scheduler-spa/v1/index.html'
ZERO_JS_PAGES = [V2, '/experiments/font-state/v1/index.html', CANARY, CANARY_FALLBACK, LIVE_TEXT, RANGE, SCHEDULER]

FIELD_SIZING = 'field-sizing:content'
ANCHOR_SIZE = 'width:anchor-size(--p width,1px)'
TIMELINE = 'animation-timeline:scroll()'
TIMELINE_SCOPE = 'timeline-scope:--probe'
VARIATION = 'font-variation-settings:"ADDR" 2'

promoted = pytest.mark.promoted
observation = pytest.mark.observation


def open_page(page, base_url, path, needs=()):
    response = page.goto(base_url + path, wait_until='load')
    assert response and response.status == 200, f'{path} not reachable'
    page.evaluate('document.fonts.ready')
    missing = [decl for decl in needs if not page.evaluate('(d) => CSS.supports(d)', decl)]
    if missing:
        pytest.skip('prerequisite unsupported: ' + '; '.join(missing))


def settle(page, ms=150):
    page.wait_for_timeout(ms)


def content(page, selector, pseudo='::before'):
    return page.evaluate(
        '([s, p]) => getComputedStyle(document.querySelector(s), p).content', [selector, pseudo]).strip('"')


def style(page, selector, prop):
    return page.evaluate('([s, p]) => getComputedStyle(document.querySelector(s))[p]', [selector, prop])


def width(page, selector):
    return page.evaluate('(s) => document.querySelector(s).getBoundingClientRect().width', selector)


def blur(page, selector):
    page.locator(selector).evaluate('(el) => el.blur()')


# ---------------------------------------------------------------- integrity

@promoted
@pytest.mark.parametrize('path', ZERO_JS_PAGES)
def test_subject_pages_are_zero_javascript(page, base_url, path):
    open_page(page, base_url, path)
    found = page.evaluate("""() => ({
        scripts: document.querySelectorAll('script').length,
        handlers: [...document.querySelectorAll('*')].flatMap(
            el => [...el.attributes].filter(a => /^on/i.test(a.name)).map(a => a.name)),
        jsUrls: document.querySelectorAll('[href^="javascript:" i], [src^="javascript:" i], [action^="javascript:" i]').length
    })""")
    assert found == {'scripts': 0, 'handlers': [], 'jsUrls': 0}


# ------------------------------------------------------ font-state v2 probes

@promoted
def test_metric_width_tracks_character_count(page, base_url, record):
    open_page(page, base_url, V2, [FIELD_SIZING])
    widths = {}
    for text in ('A', 'ABCD', 'ABCDEFGH'):
        page.fill('#metric', text)
        settle(page)
        widths[text] = width(page, '#metric')
    record['widths'] = widths
    assert [round(widths[t]) for t in ('A', 'ABCD', 'ABCDEFGH')] == [16, 64, 128]


@promoted
def test_metric_label_decodes_character_count(page, base_url, record):
    open_page(page, base_url, V2, [FIELD_SIZING, ANCHOR_SIZE])
    labels = {}
    for text in ('A', 'ABC', 'ABCDEFGH'):
        page.fill('#metric', text)
        settle(page)
        labels[text] = content(page, '.metric-meter .readout')
    record['labels'] = labels
    assert labels == {'A': '1 glyph', 'ABC': '3 glyphs', 'ABCDEFGH': '8 glyphs'}


@observation
def test_meter_labels_decode_at_initial_load(page, base_url, record):
    """Issue #2 reduction: are the anchor-sized container queries right before any edit?

    Separates "the query never evaluates against the anchored width" from "the
    query is not re-evaluated when the input's geometry changes".
    """
    open_page(page, base_url, V2, [FIELD_SIZING, ANCHOR_SIZE])
    settle(page, 300)
    labels = {name: content(page, f'{meter} .readout') for name, meter in (
        ('metric HELLO', '.metric-meter'), ('token ALICE', '.token-meter'), ('context ^AB', '.context-meter'),
        ('address 1', '.address-manual-meter'))}
    record['labels'] = labels
    assert labels == {'metric HELLO': '5 glyphs', 'token ALICE': 'decoded: ALICE (8em)',
                      'context ^AB': 'decoded: ^AB = 6.5em', 'address 1': 'ADDR=1: character A (5em)'}


CONTEXT_INTERVALS = {'^AB': (61, 70), '^BA': (46, 55), '^ABC': (292, 318), '^CBA': (145, 165)}
TOKENS = {'ALICE': 8, 'BOB': 12, 'CAROL': 16, 'DAVE': 20}
TOKEN_INPUT = {'liga': ('#token', '.token-meter'), 'calt': ('#token-calt', '.token-calt-meter')}


@promoted
@pytest.mark.parametrize('feature', ['liga', 'calt'])
def test_token_shapes_to_numeric_width(page, base_url, record, feature):
    open_page(page, base_url, V2, [FIELD_SIZING])
    selector, _ = TOKEN_INPUT[feature]
    widths = {}
    for token in TOKENS:
        page.fill(selector, token)
        blur(page, selector)
        settle(page)
        widths[token] = width(page, selector)
    record['widths'] = widths
    for token, em in TOKENS.items():
        assert abs(widths[token] - em * 12) <= 2, f'{token}: {widths[token]}px, expected {em * 12}px'


@promoted
@pytest.mark.parametrize('feature', ['liga', 'calt'])
def test_token_label_decodes_name(page, base_url, record, feature):
    open_page(page, base_url, V2, [FIELD_SIZING, ANCHOR_SIZE])
    selector, meter = TOKEN_INPUT[feature]
    labels = {}
    for token in TOKENS:
        page.fill(selector, token)
        blur(page, selector)
        settle(page)
        labels[token] = content(page, f'{meter} .readout')
    record['labels'] = labels
    for token in TOKENS:
        assert token in labels[token], f'{token} decoded as {labels[token]!r}'


@observation
@pytest.mark.parametrize('feature', ['liga', 'calt'])
def test_token_typed_key_by_key_shapes_to_numeric_width(page, base_url, record, feature):
    """Same tokens, but entered as a person would: one keystroke at a time into an emptied field.

    The promoted token tests replace the value in one piece (Playwright fill).
    The original human report (font-state v1) typed, and saw no decoding.
    """
    open_page(page, base_url, V2, [FIELD_SIZING])
    selector, _ = TOKEN_INPUT[feature]
    widths = {}
    for token in TOKENS:
        page.fill(selector, '')
        page.locator(selector).press_sequentially(token, delay=20)
        blur(page, selector)
        settle(page)
        widths[token] = width(page, selector)
    record['widths'] = widths
    for token, em in TOKENS.items():
        assert abs(widths[token] - em * 12) <= 2, f'{token}: {widths[token]}px typed, expected {em * 12}px'


@promoted
def test_typed_keystrokes_drive_metric_and_context_geometry(page, base_url, record):
    """One-to-one and contextual substitutions do survive key-by-key typing."""
    open_page(page, base_url, V2, [FIELD_SIZING])
    widths = {}
    for selector, text in (('#metric', 'ABC'), ('#context', '^BA'), ('#context', '^ABC')):
        page.fill(selector, '')
        page.locator(selector).press_sequentially(text, delay=20)
        blur(page, selector)
        settle(page)
        widths[text] = width(page, selector)
    record['widths'] = widths
    assert round(widths['ABC']) == 48
    for text in ('^BA', '^ABC'):
        low, high = CONTEXT_INTERVALS[text]
        assert low <= widths[text] <= high, f'{text}: {widths[text]}px typed, outside {low}..{high}px'


@observation
def test_v2_probe_inputs_are_pointer_reachable(page, base_url, record):
    """A mouse user must be able to click each probe input; nothing may cover its center."""
    open_page(page, base_url, V2, [FIELD_SIZING])
    hits = {}
    for selector in ('#metric', '#token', '#context', '#token-calt', '#address-manual'):
        page.locator(selector).scroll_into_view_if_needed()
        hits[selector] = page.evaluate("""(s) => {
            const el = document.querySelector(s), r = el.getBoundingClientRect();
            const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return hit === el ? 'input' : (hit ? (hit.className || hit.tagName) : 'nothing');
        }""", selector)
    record['hitAtCenter'] = hits
    assert set(hits.values()) == {'input'}, f'covered inputs: {hits}'


@promoted
def test_context_shaping_is_order_sensitive(page, base_url, record):
    open_page(page, base_url, V2, [FIELD_SIZING])
    widths = {}
    for text in ('^AB', '^BA', '^ABC', '^CBA'):
        page.fill('#context', text)
        blur(page, '#context')
        settle(page)
        widths[text] = width(page, '#context')
    record['widths'] = widths
    # Nominal widths are 65, 50, 305, 155px. Rendered widths vary by a few pixels with the
    # platform's glyph-advance rounding at this 10px size, so assert the page's own decoder
    # intervals (the ranges its container queries accept), and that order changes the width.
    for text, (low, high) in CONTEXT_INTERVALS.items():
        assert low <= widths[text] <= high, f'{text}: {widths[text]}px is outside the decoder interval {low}..{high}px'
    assert widths['^AB'] > widths['^BA'] and widths['^ABC'] > widths['^CBA']


@promoted
def test_context_label_decodes_order(page, base_url, record):
    open_page(page, base_url, V2, [FIELD_SIZING, ANCHOR_SIZE])
    labels = {}
    for text in ('^AB', '^BA'):
        page.fill('#context', text)
        blur(page, '#context')
        settle(page)
        labels[text] = content(page, '.context-meter .readout')
    record['labels'] = labels
    assert labels == {'^AB': 'decoded: ^AB = 6.5em', '^BA': 'decoded: ^BA = 5em'}


@promoted
def test_radio_selects_variable_font_address(page, base_url, record):
    open_page(page, base_url, V2, [FIELD_SIZING, VARIATION])
    widths = {}
    for addr in (1, 2, 3):
        page.check(f'#addr-{addr}')
        settle(page)
        widths[addr] = width(page, '#address-manual')
    record['widths'] = widths
    assert page.input_value('#address-manual') == '^ABC', 'the stored string must not change'
    assert [round(widths[a]) for a in (1, 2, 3)] == [60, 108, 156]


@promoted
def test_address_label_decodes_selected_character(page, base_url, record):
    open_page(page, base_url, V2, [FIELD_SIZING, VARIATION, ANCHOR_SIZE])
    labels = {}
    for addr in (1, 2, 3):
        page.check(f'#addr-{addr}')
        settle(page)
        labels[addr] = content(page, '.address-manual-meter .readout')
    record['labels'] = labels
    assert labels == {1: 'ADDR=1: character A (5em)', 2: 'ADDR=2: character B (9em)',
                      3: 'ADDR=3: character C (13em)'}


def scroll_to(page, selector, fraction):
    page.locator(selector).evaluate('(el, f) => { el.scrollLeft = (el.scrollWidth - el.clientWidth) * f }', fraction)
    settle(page, 350)


@promoted
def test_scroll_timeline_drives_progress(page, base_url, record):
    open_page(page, base_url, V2, [TIMELINE, TIMELINE_SCOPE])
    series = {}
    for fraction in (0, 0.5, 1):
        scroll_to(page, '.v2-scrollbox', fraction)
        series[str(fraction)] = width(page, '.v2-progress > div')
    record['progressWidth'] = series
    assert series['0'] < series['0.5'] < series['1']


@promoted
def test_scroll_drives_font_axis_address(page, base_url, record):
    open_page(page, base_url, V2, [TIMELINE, TIMELINE_SCOPE, VARIATION, FIELD_SIZING])
    series = {}
    for fraction in (0, 1):
        scroll_to(page, '.v2-scrollbox', fraction)
        series[str(fraction)] = width(page, '#address-scroll-v2')
    record['addressWidth'] = series
    assert round(series['0']) == 48 and round(series['1']) == 156


@observation
def test_legacy_scroll_font_size_composition(page, base_url, record):
    """v1 probe 4, kept as the legacy case: the animated input lives inside its own scroller."""
    open_page(page, base_url, V2, [TIMELINE, FIELD_SIZING])
    series = {}
    for fraction in (0, 1):
        scroll_to(page, '.scrollbox', fraction)
        series[str(fraction)] = width(page, '.scroll-token')
    record['tokenWidth'] = series
    assert round(series['0']) == 64 and round(series['1']) == 160


# ------------------------------------------------------ container-query canary

@promoted
def test_static_container_queries_match(page, base_url, record):
    open_page(page, base_url, CANARY)
    labels = {name: content(page, f'#{name}') for name in
              ('ordinary', 'absolute', 'anchorPosition', 'anchorWidth', 'anchorBoth')}
    record['labels'] = labels
    assert set(labels.values()) == {'matched'}


@promoted
def test_dynamic_anchor_sized_container_query_invalidates(page, base_url, record):
    """Issue #2: the query must follow live input geometry, not only static layout."""
    open_page(page, base_url, CANARY, [FIELD_SIZING, ANCHOR_SIZE])
    series = []
    for text in ('A', 'ABCDEFGH', 'A'):
        page.fill('#dynamicSource', text)
        settle(page)
        series.append({'value': text,
                       'containerWidth': page.evaluate(
                           "() => document.querySelector('#dynamicResult').parentElement.getBoundingClientRect().width"),
                       'label': content(page, '#dynamicResult')})
    record['series'] = series
    assert series[1]['containerWidth'] > series[0]['containerWidth'] + 50, 'anchored width did not respond'
    assert [s['label'] for s in series] == ['unmatched', 'matched', 'unmatched']


def _fallback_case(page, name):
    return {'label': content(page, f'#{name}'),
            'boxWidth': page.evaluate(
                '(n) => document.getElementById(n).parentElement.getBoundingClientRect().width', name)}


@observation
def test_container_query_uses_anchored_width_not_fallback(page, base_url, record):
    """Issue #2 reduction, font-free: static cases whose anchor-size() fallback disagrees with the anchor.

    If an engine evaluated the query against the fallback, the 140px anchor
    (fallback 20px) would read unmatched and the 20px anchor (fallback 140px)
    would read matched.
    """
    open_page(page, base_url, CANARY_FALLBACK, [ANCHOR_SIZE])
    settle(page, 300)
    cases = {name: _fallback_case(page, name) for name in ('wideAnchor', 'narrowAnchor')}
    record['cases'] = cases
    assert [round(cases[n]['boxWidth']) for n in ('wideAnchor', 'narrowAnchor')] == [140, 20], \
        'anchored box widths are not the anchors\' widths'
    assert {n: c['label'] for n, c in cases.items()} == {'wideAnchor': 'matched', 'narrowAnchor': 'unmatched'}


@observation
def test_container_query_follows_unedited_input_anchor(page, base_url, record):
    """Issue #2 reduction: an input anchor that is never edited (8 probe glyphs = 128px, fallback 0px).

    Separates "an input is the anchor" from "the geometry changed after load".
    If the input never reaches its probe-font width, the case was not tested.
    """
    open_page(page, base_url, CANARY_FALLBACK, [ANCHOR_SIZE, FIELD_SIZING])
    case = _fallback_case(page, 'inputAnchor')
    for _ in range(12):
        if round(case['boxWidth']) == 128:
            break
        settle(page, 250)
        case = _fallback_case(page, 'inputAnchor')
    record['case'] = case
    if round(case['boxWidth']) != 128:
        pytest.skip(f'prerequisite unsupported: unedited input anchor measured {case["boxWidth"]:.1f}px, not 128px')
    assert case['label'] == 'matched'


# ------------------------------------------------------ geometric oracles

@promoted
def test_live_text_length_readout(page, base_url, record):
    open_page(page, base_url, LIVE_TEXT, [FIELD_SIZING, ANCHOR_SIZE])
    labels = {}
    for text in ('', 'a', 'abcd', 'a' * 16, 'a' * 21):
        page.fill('#scalar', text)
        settle(page)
        labels[str(len(text))] = content(page, '.scalar-readout', '::after')
    record['labels'] = labels
    # The decoder is finite: it saturates at its last threshold (16).
    assert labels == {'0': '≈ 0 chars', '1': '≈ 1+ chars', '4': '≈ 4+ chars',
                      '16': '≈ 16+ chars', '21': '≈ 16+ chars'}


@promoted
def test_textarea_row_count_readout(page, base_url, record):
    open_page(page, base_url, LIVE_TEXT, [FIELD_SIZING, 'height:anchor-size(--p height,1px)'])
    labels = {}
    for rows in (1, 2, 3, 5, 10):
        page.fill('#list', '\n'.join('abcdefghij'[:rows]))
        settle(page)
        labels[str(rows)] = content(page, '.list-readout', '::after')
    page.fill('#list', 'x' * 60)  # one long explicit line must not count as rows
    settle(page)
    labels['1 long line'] = content(page, '.list-readout', '::after')
    record['labels'] = labels
    assert labels == {'1': '≈ 1 row', '2': '≈ 2+ rows', '3': '≈ 3+ rows', '5': '≈ 5+ rows',
                      '10': '≈ 8+ rows', '1 long line': '≈ 1 row'}


@promoted
def test_textarea_line_identity_is_not_observable(page, base_url, record):
    """Null result, asserted: the geometry channel sees (rows, longest line) only.

    Different line contents and different line orders with the same aggregate
    signature are indistinguishable to CSS on this page.
    """
    open_page(page, base_url, LIVE_TEXT, [FIELD_SIZING, 'height:anchor-size(--p height,1px)'])
    seen = {}
    for text in ('aaa\nbbbbbb', 'bbbbbb\naaa', 'xyz\nqrstuv'):
        page.fill('#signature', text)
        settle(page)
        seen[text] = [content(page, '.sig-lines', '::after'), content(page, '.sig-width', '::after'),
                      width(page, '#signature'), style(page, '#signature', 'height')]
    record['signatures'] = seen
    values = list(seen.values())
    if values[0][:2] != ['rows≥2', 'max-line≥6']:
        # The readouts do not respond at all here, so the question of identity was not tested.
        pytest.skip(f'prerequisite unsupported: signature readouts did not respond ({values[0][:2]})')
    assert values[0] == values[1] == values[2]


@observation
def test_control_value_function_is_parsed(page, base_url):
    open_page(page, base_url, LIVE_TEXT, ['content:control-value()'])
    assert content(page, '.cv-status', '::after') == 'control-value(): parser says supported'


@observation
def test_range_thumb_anchor_oracle_decodes_value(page, base_url, record):
    open_page(page, base_url, RANGE, ['container-type:anchored', 'position-try-fallbacks:flip-inline'])
    labels = {}
    page.locator('#duration').focus()
    page.keyboard.press('Home')
    for value in range(5):
        settle(page)
        labels[page.input_value('#duration')] = content(page, '.duration-value', '::after')
        page.keyboard.press('ArrowRight')
    record['labels'] = labels
    assert labels == {'0': '30 minutes', '1': '45 minutes', '2': '60 minutes', '3': '75 minutes', '4': '90 minutes'}


@observation
def test_textarea_anchored_fallback_oracle_decodes_rows(page, base_url, record):
    open_page(page, base_url, RANGE, ['container-type:anchored', 'position-try-fallbacks:flip-block', FIELD_SIZING])
    labels = {}
    for rows in (1, 2, 3, 4, 5):
        page.fill('#people', '\n'.join('ABCDE'[:rows]))
        settle(page)
        labels[str(rows)] = content(page, '.people-value', '::after')
    record['labels'] = labels
    assert labels == {'1': '1', '2': '2', '3': '3', '4': '4', '5': '5+'}


# ------------------------------------------------------ scheduler SPA v1

def card(page, n):
    return {'column': style(page, f'#post-{n}', 'gridColumnStart'), 'row': style(page, f'#post-{n}', 'gridRowStart'),
            'display': style(page, f'#post-{n}', 'display'), 'editor': style(page, f'#post-{n} .editor', 'display'),
            'channel': content(page, f'#post-{n} .chan')}


def summary(page):
    return content(page, '#summary')


def open_scheduler(page, base_url):
    open_page(page, base_url, SCHEDULER)
    if not page.evaluate("() => CSS.supports('selector(:has(*))')"):
        pytest.skip('prerequisite unsupported: selector(:has(*))')


@promoted
def test_scheduler_day_and_time_radios_place_card(page, base_url, record):
    open_scheduler(page, base_url)
    before = card(page, 1)
    page.check('#sel-1')
    page.check('#post-1 .day [value="wed"]')
    page.check('#post-1 .time [value="pm"]')
    settle(page)
    after = card(page, 1)
    record.update(before=before, after=after)
    assert (before['column'], before['row']) == ('2', '2')
    assert (after['column'], after['row']) == ('4', '6')


@promoted
def test_scheduler_selection_opens_exactly_one_editor(page, base_url, record):
    open_scheduler(page, base_url)
    states = {}
    for choice in ('sel-2', 'sel-3', 'sel-none'):
        page.check(f'#{choice}')
        settle(page)
        states[choice] = [card(page, n)['editor'] for n in (1, 2, 3, 4)]
    record['editors'] = states
    assert states == {'sel-2': ['none', 'block', 'none', 'none'], 'sel-3': ['none', 'none', 'block', 'none'],
                      'sel-none': ['none'] * 4}


@promoted
def test_scheduler_unscheduled_post_moves_to_drafts_and_count_drops(page, base_url, record):
    open_scheduler(page, base_url)
    start = (card(page, 1)['row'], card(page, 4)['row'], summary(page))
    page.check('#sel-1')
    page.uncheck('#on-1')
    settle(page)
    end = (card(page, 1)['row'], summary(page))
    record.update(start=start, end=end)
    assert start == ('2', '13', 'Scheduled posts ready: 3 of 4')
    assert end == ('10', 'Scheduled posts ready: 2 of 4')


@promoted
def test_scheduler_empty_text_is_flagged_and_not_counted(page, base_url, record):
    open_scheduler(page, base_url)
    page.fill('#text-2', '')
    settle(page)
    flagged = (content(page, '#post-2 .chan', '::after'), summary(page))
    page.fill('#text-2', 'Photo set, take two')
    settle(page)
    cleared = (content(page, '#post-2 .chan', '::after'), summary(page))
    record.update(flagged=flagged, cleared=cleared)
    assert flagged == (' (needs text)', 'Scheduled posts ready: 2 of 4')
    assert cleared == ('none', 'Scheduled posts ready: 3 of 4')


@promoted
def test_scheduler_channel_select_relabels_and_filter_hides(page, base_url, record):
    open_scheduler(page, base_url)
    page.check('#sel-3')
    page.select_option('#chan-3', 'photo')
    settle(page)
    relabeled = card(page, 3)['channel']
    page.uncheck('#show-photo')
    settle(page)
    hidden = [card(page, n)['display'] for n in (1, 2, 3, 4)]
    page.check('#show-photo')
    settle(page)
    shown = [card(page, n)['display'] for n in (1, 2, 3, 4)]
    record.update(relabeled=relabeled, hidden=hidden, shown=shown)
    assert relabeled == 'Photo'
    assert hidden == ['block', 'none', 'none', 'block']
    assert shown == ['block'] * 4


@promoted
def test_scheduler_list_view_orders_by_day_and_time(page, base_url, record):
    open_scheduler(page, base_url)
    page.check('#view-list')
    settle(page)
    listed = {'board': style(page, '#board', 'display'),
              'order': [style(page, f'#post-{n}', 'order') for n in (1, 2, 3, 4)],
              'top': [page.evaluate('(s) => document.querySelector(s).getBoundingClientRect().top', f'#post-{n}')
                      for n in (1, 2, 3, 4)]}
    page.check('#view-week')
    settle(page)
    listed['boardAfter'] = style(page, '#board', 'display')
    record.update(listed)
    assert listed['board'] == 'flex' and listed['boardAfter'] == 'grid'
    assert listed['order'] == ['1', '6', '9', '20']
    assert listed['top'] == sorted(listed['top'])


@promoted
def test_scheduler_reset_restores_default_week(page, base_url, record):
    open_scheduler(page, base_url)
    default = ([card(page, n) for n in (1, 2, 3, 4)], summary(page))
    page.check('#sel-1')
    page.check('#post-1 .day [value="fri"]')
    page.uncheck('#on-1')
    page.fill('#text-2', '')
    page.uncheck('#show-news')
    page.check('#view-list')
    settle(page)
    changed = ([card(page, n) for n in (1, 2, 3, 4)], summary(page))
    page.click('#reset')
    settle(page)
    restored = ([card(page, n) for n in (1, 2, 3, 4)], summary(page))
    record.update(summaryChanged=changed[1], summaryRestored=restored[1])
    assert changed != default
    assert restored == default
