"""Limit-order-with-price-protection fill model (paper backtest engine).

Plain market orders are not accepted from algos; the engine must not book
every signal as filled. Unfilled signal = no trade, no charges. Fill price
is never worse than the limit; slippage is separate and clamped by it.
"""
import json, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def run_js(expr):
    engine = (ROOT / 'cloudflare-site/site/assets/engine.js').read_text()
    script = ("global.window={TA_DATA:{chargePerTrade:61}};"
              "global.localStorage={getItem:()=>null,setItem:()=>{}};\n"
              + engine + "\nconsole.log(JSON.stringify(" + expr + "))")
    out = subprocess.run(['node', '-e', script], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)

# 50 flat bars, one sharp drop (fade signal: RSI < 30), then a chosen bar 51.
CANDLES = """(() => { const cs=[];
  for (let i=0;i<50;i++) cs.push({t:1767225600+i*300,o:100,h:100.1,l:99.9,c:100});
  cs.push({t:1767225600+50*300,o:100,h:100,l:89.9,c:90});
  cs.push(BAR51);
  for (let i=52;i<70;i++) cs.push({t:1767225600+i*300,o:TAIL,h:TAIL+0.5,l:TAIL-0.5,c:TAIL});
  return cs; })()"""

def backtest(bar51, tail):
    candles = CANDLES.replace('BAR51', bar51).replace('TAIL', str(tail))
    return run_js(f"window.TA.backtest({candles},'fade','balanced')")

def test_limit_fill_unit_never_worse_than_limit():
    r = run_js("""({gapUp: window.TA.limitFill({o:110,h:111,l:109,c:110},100.1,'buy'),
      atLimit: window.TA.limitFill({o:100.1,h:101,l:100,c:100.5},100.1,'buy'),
      gapDown: window.TA.limitFill({o:90,h:91,l:89,c:90},99.9,'sell'),
      sellAtLimit: window.TA.limitFill({o:99.9,h:100,l:99,c:99.5},99.9,'sell')})""")
    assert r['gapUp'] is None          # never traded at/below buy limit
    assert r['atLimit'] <= 100.1       # slippage clamped by the limit
    assert r['gapDown'] is None        # never traded at/above sell limit
    assert r['sellAtLimit'] >= 99.9

def test_unfilled_signal_is_not_a_trade_and_pays_no_charges():
    # Signal close 90 -> buy limit 90.09 (10 bps protection). Next bar gaps
    # to 110 and never comes back: order unfilled.
    r = backtest("{t:1767225600+51*300,o:110,h:111,l:109,c:110}", 110)
    assert r['signals'] == 1
    assert r['unfilledSignals'] == 1
    assert r['filledSignals'] == 0
    assert r['trades'] == []
    assert r['charges'] == 0
    assert r['net'] == 0
    assert 'unfilled signals are not counted' in r['fillModel']['label']

def test_filled_signal_fill_price_within_limit_charges_only_on_fill():
    # Next bar trades through the 90.09 limit: fills, price <= limit.
    r = backtest("{t:1767225600+51*300,o:90.05,h:90.4,l:89.8,c:90.2}", 92)
    assert r['signals'] >= 1
    assert r['filledSignals'] >= 1
    assert len(r['trades']) >= 1
    for t in r['trades']:
        assert t['buy'] <= t['limit'] + 1e-9
        assert t['charges'] == 61
    assert r['charges'] == 61 * len(r['trades'])

def test_ui_labels_limit_fill_model():
    app = (ROOT / 'cloudflare-site/site/assets/app.js').read_text()
    pages = (ROOT / 'cloudflare-site/site/assets/pages.js').read_text()
    assert 'unfilled signals are not counted' in app
    assert 'limit order with price protection' in pages.lower()
    assert 'entry fills at the next bar open' not in pages
