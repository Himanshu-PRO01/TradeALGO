import json, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def run_js(expr):
    engine = (ROOT/'cloudflare-site/site/assets/engine.js').read_text()
    script = "global.window={TA_DATA:{chargePerTrade:61}};global.localStorage={getItem:()=>null,setItem:()=>{}};\n"+engine+"\nconsole.log(JSON.stringify("+expr+"))"
    out = subprocess.run(['node','-e',script],capture_output=True,text=True,timeout=30)
    assert out.returncode==0, out.stderr
    return json.loads(out.stdout)

def test_bs_put_call_parity_and_intrinsic():
    r=run_js("({c:window.TA.bsPrice(26000,26000,7/365,0.13,'call'),p:window.TA.bsPrice(26000,26000,7/365,0.13,'put'),exp:window.TA.bsPrice(25000,26000,0,0.13,'put')})")
    assert abs(r['c']-r['p'])<40 and r['c']>50 and r['exp']==1000

def test_parse_ai_strategy_clamps_and_rejects():
    r=run_js("window.TA.parseAiStrategy({name:'X',direction:'bear_call',otmSteps:99,widthSteps:0,ivPct:99,holdBars:999,stopPctOfMaxLoss:1,targetPctOfCredit:999,rationale:'r'})")
    assert r['otmSteps']==4 and r['widthSteps']==1 and r['ivPct']==30 and r['holdBars']==60
    assert run_js("window.TA.parseAiStrategy(null)") is None
    assert run_js("window.TA.parseAiStrategy({direction:'bull_put'})") is None

def test_synthetic_spread_backtest_labelled_oos():
    candles="Array.from({length:600},(_,i)=>{const d=new Date(Date.UTC(2026,11,1+Math.floor(i/75),4,0)+ (i%75)*300000);const c=26000+Math.sin(i/20)*80;return{t:d.getTime()/1000,o:c,h:c+5,l:c-5,c}})"
    r=run_js(f"window.TA.optionsSpreadBacktest({candles},{{instrument:'NIFTY',direction:'bull_put',ivPct:13}})")
    assert r['synthetic'] is True and 'MODELLED' in r['label'] and 'not real' in r['label']
    assert r['trades'] and all(t['synthetic'] for t in r['trades'])
    assert r['oos']['trades']>0 and r['charges']>0

def test_ai_endpoint_deadline_strategy_no_key_leak():
    for f in ['cloudflare-site/site/functions/api/ai.js','cloudflare-site/site/_worker.js']:
        s=(ROOT/f).read_text()
        assert 'deadline' in s and '22000' in s and 'strategyMode' in s
        assert 'max_tokens: strategyMode ? 550 : 350' in s
        assert 'console.log' not in s and 'NVIDIA_API_KEY' in s  # env only
    pages=(ROOT/'cloudflare-site/site/assets/pages.js').read_text()
    assert 'Synthetic/modelled, not real premiums' in pages
    assert 'AI-generated, unproven' in pages
