import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_content_extra_keys_all_have_pages():
    """Every EXTRA/MORE key must correspond to a real page in TA_PAGES or NAV.
    Guards against future drift where copy gets added for pages that don't exist."""
    content = (ROOT / 'cloudflare-site/site/assets/content.js').read_text()
    pages = (ROOT / 'cloudflare-site/site/assets/pages.js').read_text()
    app = (ROOT / 'cloudflare-site/site/assets/app.js').read_text()

    # Keys in EXTRA: indented 4 spaces followed by word + colon at start of line
    extra_match = re.search(r'const EXTRA\s*=\s*\{(.*?)^\s*\};', content, re.M | re.S)
    extra_keys = set(re.findall(r'^\s{4}(\w+):', extra_match.group(1), re.M)) if extra_match else set()

    more_match = re.search(r'const MORE\s*=\s*\{(.*?)^\s*\};', content, re.M | re.S)
    more_keys = set(re.findall(r'^\s{4}(\w+):', more_match.group(1), re.M)) if more_match else set()

    # Page keys defined in pages.js TA_PAGES object
    page_keys = set(re.findall(r'^(\w+):\s*\(\)\s*=>', pages, re.M))

    # NAV array from app.js
    nav_match = re.search(r'const NAV = \[([^\]]+)\]', app)
    nav_keys = set(re.findall(r'"(\w+)"', nav_match.group(1))) if nav_match else set()

    orphans = (extra_keys | more_keys) - page_keys - nav_keys
    assert not orphans, f"content.js has orphan EXTRA/MORE entries for non-existent pages: {sorted(orphans)}"
