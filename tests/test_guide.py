import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(f):
    return (ROOT / f).read_text()


def test_guide_page_fully_wired():
    """Guide page must be: in NAV, INFO_PAGES, DO_THIS, TA_PAGES, EXTRA, sidebar."""
    app = read('cloudflare-site/site/assets/app.js')
    pages = read('cloudflare-site/site/assets/pages.js')
    html = read('cloudflare-site/site/index.html')
    content = read('cloudflare-site/site/assets/content.js')

    nav = re.search(r'const NAV = \[([^\]]+)\]', app).group(1)
    assert '"guide"' in nav, "guide missing from NAV"

    info = re.search(r'const INFO_PAGES = \[([^\]]+)\]', app).group(1)
    assert '"guide"' in info, "guide missing from INFO_PAGES"

    assert re.search(r'\bguide:\s*"', app), "guide missing from DO_THIS"
    assert re.search(r'\bguide:\s*\(\)\s*=>', pages), "guide page function missing from TA_PAGES"
    assert re.search(r'\n\s+guide:', content), "guide content missing from EXTRA"

    assert 'href="#guide"' in html and 'data-p="guide"' in html, "guide sidebar link missing"


def test_guide_quick_cards_point_to_real_pages():
    """Every quick-card inside the guide EXTRA references a page in NAV."""
    app = read('cloudflare-site/site/assets/app.js')
    content = read('cloudflare-site/site/assets/content.js')
    nav = set(re.findall(r'"(\w+)"', re.search(r'const NAV = \[([^\]]+)\]', app).group(1)))

    # Find guide EXTRA block — from "\n    guide:" to the next top-level EXTRA key or end of object
    m = re.search(r'\n\s{4}guide:\s*\n(.*?)(?=\n\s{4}\w+:|^\s{2}\})', content, re.S)
    if not m:
        m = re.search(r'\n\s+guide:\s*\n(.*?)(?=\n\s+\};)', content, re.S)
    assert m, "guide EXTRA block not extractable"
    block = m.group(1)

    # Quick card keys: ["key", "icon", "title", "desc"]
    for km in re.finditer(r'\["([a-z]+)",\s*"[^"]+",\s*"[^"]+"', block):
        key = km.group(1)
        assert key in nav, f"guide quick card #{key} not in NAV"


def test_guide_no_false_live_claim():
    """Guide must not claim data is live — must stay honest."""
    content = read('cloudflare-site/site/assets/content.js')
    m = re.search(r'\n\s{4}guide:\s*\n(.*?)(?=\n\s{4}\w+:|^\s{2}\})', content, re.S)
    if not m:
        m = re.search(r'\n\s+guide:\s*\n(.*?)(?=\n\s+\};)', content, re.S)
    assert m, "guide block not extractable — regex likely stale after formatting change"
    block = m.group(1)
    for lm in re.finditer(r'\bLIVE\b', block):
        ctx = block[max(0, lm.start() - 60):lm.end() + 30]
        assert ('delayed' in ctx.lower() or 'never' in ctx.lower()
                or 'LIVE TRADING' in ctx), f"guide claims LIVE incorrectly: {ctx!r}"
