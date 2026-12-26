from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(f): return (ROOT/f).read_text()
def test_numbers_distinguished():
    data=read('cloudflare-site/site/assets/data.js')
    assert 'candidatesTested: 1277' in data
    assert 'variantsTested:' in data and 'NOT distinct strategies' in data
    pages=read('cloudflare-site/site/assets/pages.js')
    assert 'talk you OUT of bad trades' in pages
    assert 'parameter variants' in pages and 'not distinct strategies' in pages
    assert '0 sellable edge' in pages
    assert 'not SEBI-registered' in pages
    assert '15 lakh strategies' not in pages
