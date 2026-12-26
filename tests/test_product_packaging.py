import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def read(f): return (ROOT / f).read_text()

def test_pricing_fully_wired():
    app = read('cloudflare-site/site/assets/app.js')
    pages = read('cloudflare-site/site/assets/pages.js')
    html = read('cloudflare-site/site/index.html')
    content = read('cloudflare-site/site/assets/content.js')
    nav = re.search(r'const NAV = \[([^\]]+)\]', app).group(1)
    assert '"pricing"' in nav
    info = re.search(r'const INFO_PAGES = \[([^\]]+)\]', app).group(1)
    assert '"pricing"' in info
    assert re.search(r'\bpricing:\s*"', app)
    assert re.search(r'^pricing:\s*\(\)\s*=>', pages, re.M)
    assert re.search(r'\n\s{4}pricing:', content)
    assert 'href="#pricing"' in html and 'data-p="pricing"' in html
    assert 'pricing() {' in app  # waitlist BIND

def test_pricing_offer_clear_and_honest():
    pages = read('cloudflare-site/site/assets/pages.js')
    content = read('cloudflare-site/site/assets/content.js')
    assert '₹199' in pages and '₹0' in pages
    assert 'Safety tools stay free' in pages
    assert 'no payment is taken' in pages
    assert 'only in this browser' in pages  # waitlist honesty
    assert 'ta_pro_waitlist' in read('cloudflare-site/site/assets/app.js')
    assert 'SMALL-CAPITAL' in pages
    assert 'candidatesTested' in pages  # proof from data, not hand-written

def test_no_profit_claims_anywhere_new():
    for f in ['cloudflare-site/site/assets/pages.js', 'cloudflare-site/site/assets/content.js']:
        s = read(f)
        for bad in ['100% profit', 'guaranteed returns', 'guaranteed profit', 'sure-shot profit', 'winning strategy guaranteed']:
            assert bad not in s.lower(), (f, bad)
    pages = read('cloudflare-site/site/assets/pages.js')
    assert 'No profit guarantee' in pages or 'no profit guarantee' in pages

def test_pricing_polish():
    pages = read('cloudflare-site/site/assets/pages.js')
    content = read('cloudflare-site/site/assets/content.js')
    app = read('cloudflare-site/site/assets/app.js')
    assert 'One customer. One problem. One tool.' in content
    assert '✓ fair-use free' in content and 'fair-use free' in pages
    assert 'id="wlJump"' in pages and 'Notify me when Pro launches' in pages
    assert 'id="proWaitlist"' in pages
    assert 'wlJump' in app and 'scrollIntoView' in app
