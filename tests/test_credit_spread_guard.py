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

def test_planning_mode_ignores_session_only():
    # Saturday + expiry same day: blocked normally, passes session in planning
    sat = "new Date('2026-12-26T05:00:00Z')"
    r = run_js(f"window.TA.creditSpread({{...{BASE},expiryISO:'2026-12-26',planning:true}},{sat})")
    assert not any('Market closed' in x or 'Expiry day' in x for x in r['reasons'])
    assert any('Planning mode' in x for x in r['notes'])

def test_broker_presets_and_custom():
    r = run_js(f"window.TA.creditSpread({{...{BASE},broker:'fyers_prime'}},{NOW})")
    assert r['perOrder'] == 15 and r['costs']['brokerage'] == 60
    r2 = run_js(f"window.TA.creditSpread({{...{BASE},broker:'custom',brokerPerOrder:10}},{NOW})")
    assert r2['perOrder'] == 10 and r2['costs']['brokerage'] == 40
    # STT 0.15% of sell premium value: 120*20*0.0015 = 3.6
    assert abs(r['costs']['stt'] - 3.6) < 1e-9

def test_suggest_strikes():
    r = run_js("window.TA.suggestStrikes(82437,'SENSEX','bull_put')")
    assert r == {'atm': 82400, 'shortStrike': 82200, 'longStrike': 82000, 'step': 100}
    r2 = run_js("window.TA.suggestStrikes(25820,'NIFTY','bear_call')")
    assert r2['atm'] == 25800 and r2['shortStrike'] == 25900 and r2['longStrike'] == 26000

def test_capital_fit_example_computed():
    r = run_js("window.TA.capitalFitExample(10000,0.7,'2026-12-31')")
    s, n = r[0], r[1]
    assert s['instrument'] == 'SENSEX' and s['grossMaxLoss'] == 200*20 and s['fits']
    assert n['instrument'] == 'NIFTY' and n['grossMaxLoss'] == 100*65 and n['fits']  # 6500 <= 7000
    r2 = run_js("window.TA.capitalFitExample(1000,0.7,'2026-12-31')")
    assert not r2[0]['fits'] and not r2[1]['fits']

def test_zero_custom_brokerage_respected():
    # Rs0/order is intentional: brokerage 0, not silently Rs20x4=80
    r = run_js(f"window.TA.creditSpread({{...{BASE},broker:'custom',brokerPerOrder:'0'}},{NOW})")
    assert r['perOrder'] == 0 and r['costs']['brokerage'] == 0
    r_num = run_js(f"window.TA.creditSpread({{...{BASE},broker:'custom',brokerPerOrder:0}},{NOW})")
    assert r_num['perOrder'] == 0 and r_num['costs']['brokerage'] == 0
    # GST also drops with zero brokerage (no GST on brokerage component)
    r20 = run_js(f"window.TA.creditSpread({{...{BASE},broker:'custom',brokerPerOrder:'20'}},{NOW})")
    assert r20['costs']['brokerage'] == 80 and r['costs']['total'] < r20['costs']['total'] - 80

def test_empty_or_invalid_custom_brokerage_falls_back():
    for raw in ("''", "'abc'", "'-5'", "null", "undefined"):
        r = run_js(f"window.TA.creditSpread({{...{BASE},broker:'custom',brokerPerOrder:{raw}}},{NOW})")
        assert r['perOrder'] == 20, raw
    assert run_js("window.TA.readPerOrderFee('15')") == 15
    assert run_js("window.TA.readPerOrderFee(' 0 ')") == 0

def test_auto_spot_cleared_on_instrument_switch_manual_preserved():
    auto = "{value:'25820',source:'auto',instrument:'NIFTY'}"
    r = run_js(f"window.TA.spotAfterInstrumentChange({auto},'SENSEX')")
    assert r['cleared'] and r['value'] == '' and r['source'] == 'manual'
    # same instrument: kept
    r2 = run_js(f"window.TA.spotAfterInstrumentChange({auto},'NIFTY')")
    assert not r2['cleared'] and r2['value'] == '25820'
    # manual typed spot survives a switch
    manual = "{value:'80000',source:'manual',instrument:null}"
    r3 = run_js(f"window.TA.spotAfterInstrumentChange({manual},'NIFTY')")
    assert not r3['cleared'] and r3['value'] == '80000'

def test_app_wires_spot_source_and_raw_custom_fee():
    app = (ROOT / 'cloudflare-site/site/assets/app.js').read_text()
    assert 'spotAfterInstrumentChange' in app and '"csInst").addEventListener("change"' in app
    assert 'brokerPerOrder: $("csBrokerCustom").value' in app  # raw string, '' stays empty not 0


def test_nan_premiums_fail_closed():
    r = run_js(f"window.TA.creditSpread({{...{BASE},shortPremium:NaN}},{NOW})")
    assert not r['deployable'] and any('Premiums must be numbers' in x for x in r['reasons'])
