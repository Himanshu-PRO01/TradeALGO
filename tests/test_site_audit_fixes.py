from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(p): return (ROOT/p).read_text()
def test_dead_locked_pages_hidden_from_nav():
    html=read('cloudflare-site/site/index.html')
    assert 'data-p="memebot"' not in html
    assert 'data-p="live"' not in html
    assert 'og:title' in html
def test_builder_next_bar_and_slippage():
    js=read('cloudflare-site/site/assets/engine.js')
    assert 'pending = true' in js and 'cs[i].o * (1 + SLIPPAGE)' in js
    assert 'pos = { entry: p' not in js
    assert 'SLIPPAGE = 0.0002' in js
def test_dates_visible():
    assert 'Last updated:' in read('cloudflare-site/site/assets/pages.js')
    assert 'Results date is shown above' in read('cloudflare-site/site/strategy-lab.html')
