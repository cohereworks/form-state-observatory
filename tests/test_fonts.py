from pathlib import Path
from fontTools.ttLib import TTFont

BASE = Path(__file__).resolve().parents[1] / 'experiments/font-state/v2/generated'


def test_generated_font_tables():
    required = ['ProbeMetric', 'ProbeToken', 'ProbeContext', 'ProbeTokenContext', 'ProbeAddress']
    for name in required:
        assert (BASE / f'{name}.woff2').is_file(), f'Missing generated asset: {name}'
        font = TTFont(BASE / f'{name}.ttf')
        assert font['head'].unitsPerEm == 1000
        assert font['hmtx'].metrics
        if name == 'ProbeAddress':
            assert [a.axisTag for a in font['fvar'].axes] == ['ADDR']
            assert hasattr(font['GSUB'].table, 'FeatureVariations')
        font.close()


def test_font_generation_is_byte_reproducible():
    """With SOURCE_DATE_EPOCH fixed, two builds produce identical files."""
    import hashlib
    import os
    import subprocess
    import sys

    def build():
        env = dict(os.environ, SOURCE_DATE_EPOCH=os.environ.get('SOURCE_DATE_EPOCH', '1760400000'))
        subprocess.run([sys.executable, str(BASE.parent / 'generate_fonts.py')], check=True, env=env,
                       capture_output=True)
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(BASE.glob('Probe*.*'))}

    first, second = build(), build()
    assert len(first) == 10 and first == second
