import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]

def test_site_health_defaults_to_live_url():
    text = (ROOT / "scripts/check_live_site.py").read_text()
    # Site moved off deleted Streamlit app to Cloudflare Pages (2026-12-21);
    # health check must default to the live Cloudflare URL and ignore any
    # stale streamlit.app SITE_URL secret.
    assert 'DEFAULT_URL = "https://tradealgo-git.pages.dev"' in text
    assert '"streamlit.app" in env_url' in text
    assert "tradingalgov2.streamlit.app" not in text

def test_swarm_section_numbers_unique():
    text = (ROOT / "pages/27_Swarm_Simulation_Lab.py").read_text()
    nums = re.findall(r'## (\d+[a-z]?)\.', text)
    assert len(nums) == len(set(nums)), nums
