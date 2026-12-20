import pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[1]

def test_site_health_defaults_to_live_url():
    text = (ROOT / "scripts/check_live_site.py").read_text()
    assert 'os.environ.get("SITE_URL") or "https://tradingalgov2.streamlit.app"' in text

def test_swarm_section_numbers_unique():
    text = (ROOT / "pages/27_Swarm_Simulation_Lab.py").read_text()
    nums = re.findall(r'## (\d+[a-z]?)\.', text)
    assert len(nums) == len(set(nums)), nums
