import json, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def run_js(expr):
    engine = (ROOT / 'cloudflare-site/site/assets/engine.js').read_text()
    script = "global.window={TA_DATA:{chargePerTrade:61}};global.localStorage={getItem:()=>null,setItem:()=>{}};\n" + engine + "\nconsole.log(JSON.stringify(" + expr + "))"
    out = subprocess.run(['node', '-e', script], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)

# Wednesday 2026-12-30 10:30 IST = 05:00 UTC, inside entry window, not expiry
NOW = "new Date('2026-12-30T05:00:00Z')"
BASE = "{instrument:'SENSEX',direction:'bull_put',capital:10000,buffer:0.7,shortStrike:82000,longStrike:81800,shortPremium:120,longPremium:70,expiryISO:'2026-12-31'}"

def test_sensex_dec2026_lot20_thursday():
    r = run_js(f"window.TA.creditSpread({BASE},{NOW})")
    assert r['lot'] == 20 and r['expiryName'] == 'Thursday'
    assert r['maxProfit'] == 1000 and r['maxLoss'] == 3000 and r['breakeven'] == 81950

def test_sensex_jan2027_lot25():
    r = run_js(f"window.TA.creditSpread({{...{BASE},expiryISO:'2027-01-07'}},{NOW})")
    assert r['lot'] == 25

def test_nifty_lot65_tuesday():
    r = run_js(f"window.TA.creditSpread({{instrument:'NIFTY',direction:'bear_call',capital:50000,buffer:0.7,shortStrike:26000,longStrike:26100,shortPremium:80,longPremium:40,expiryISO:'2027-01-05'}},{NOW})")
    assert r['lot'] == 65 and r['expiryName'] == 'Tuesday' and r['breakeven'] == 26040

def test_capital_and_cost_guards_reject():
    r = run_js(f"window.TA.creditSpread({{...{BASE},capital:2000}},{NOW})")
    assert not r['deployable'] and any('Max loss' in x for x in r['reasons'])

def test_expiry_day_and_window_block():
    # Thursday 2026-12-31 10:30 IST, expiry same day
    r = run_js(f"window.TA.creditSpread({BASE},new Date('2026-12-31T05:00:00Z'))")
    assert any('Expiry day' in x for x in r['reasons'])
    # Saturday: market closed
    r2 = run_js(f"window.TA.creditSpread({BASE},new Date('2026-12-26T05:00:00Z'))")
    assert any('Market closed' in x for x in r2['reasons'])

def test_no_streamlit_and_honest_labels():
    pages = (ROOT / 'cloudflare-site/site/assets/pages.js').read_text()
    assert 'not live prices' in pages and 'Thursday expiry' in pages
    assert not (ROOT / 'app.py').exists()
