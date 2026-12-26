from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = (ROOT / "cloudflare-site/site/assets/style.css").read_text()
HTML = (ROOT / "cloudflare-site/site/index.html").read_text()


def test_warm_accent_palette_present():
    for token in ("--indigo:#6366f1", "--violet:#a855f7", "--coral:#fb7185", "--gold:#f59e0b"):
        assert token in CSS
    assert "linear-gradient(92deg,#a5b4fc,#c084fc 48%,#fbbf24)" in CSS


def test_green_blue_no_longer_dominates_brand():
    # Green remains only for semantic positive/open states, not the logo,
    # primary buttons, active navigation, or page background wash.
    assert "#20d9a0" not in HTML
    assert "#2563eb" not in HTML
    assert "linear-gradient(92deg,#4f46e5,#9333ea 58%,#db2777)" in CSS
    assert CSS.count("32,217,160") <= 10


def test_cards_get_rotating_accent_colours():
    for nth in ("4n+1", "4n+2", "4n+3", "4n)"):
        assert f".grid>.card:nth-child({nth}" in CSS
    assert "rgba(245,158,11,.72)" in CSS
    assert "rgba(251,113,133,.70)" in CSS
