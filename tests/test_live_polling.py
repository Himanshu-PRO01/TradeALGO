import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(f):
    return (ROOT / f).read_text()


def test_start_stop_polling_exported():
    e = read('cloudflare-site/site/assets/engine.js')
    assert 'startLivePolling' in e and 'stopLivePolling' in e
    assert '_pollGen' in e and 'gen !== _pollGen' in e
    assert 'startLivePolling, stopLivePolling, lastFetchAge, fmtAge' in e


def test_polling_interval_market_aware():
    e = read('cloudflare-site/site/assets/engine.js')
    assert 'marketOpen() ? 60000 : 300000' in e


def test_cached_fallback_does_not_reset_age():
    # Honesty: a cached-data fallback is not a fresh fetch.
    e = read('cloudflare-site/site/assets/engine.js')
    assert 'startsWith("Cached")' in e


def test_route_stops_polling_on_nav():
    a = read('cloudflare-site/site/assets/app.js')
    assert 'TA.stopLivePolling()' in a
    assert 'clearInterval(window._ageTimer)' in a


def test_desk_and_markets_start_polling():
    a = read('cloudflare-site/site/assets/app.js')
    assert a.count('pollInto("') >= 2  # desk + markets
    assert 'TA.startLivePolling(' in a
    pages = read('cloudflare-site/site/assets/pages.js')
    assert 'id="mktAge"' in pages and 'id="lmAge"' in pages


def test_no_live_label_added():
    # Critical honesty guard: delayed Yahoo data must never be claimed LIVE.
    # Allowed: the "never labelled LIVE" disclaimers and the locked
    # "LIVE TRADING" page name (a feature name, not a data claim).
    pages = read('cloudflare-site/site/assets/pages.js')
    assert pages.count('never labelled LIVE') >= 2
    assert 'LIVE MARKETS' not in pages
    for m in re.finditer(r'\bLIVE\b', pages):
        ctx = pages[max(0, m.start() - 40):m.end() + 20]
        assert 'never labelled' in ctx or 'LIVE TRADING' in ctx, ctx
    app = read('cloudflare-site/site/assets/app.js')
    assert not re.search(r'\bLIVE\b', app)
    # Delayed labelling stays in the refresh path.
    assert 'Delayed · auto-refresh every 60s' in app
