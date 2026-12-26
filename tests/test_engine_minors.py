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

def test_oos_split_under_5_trades_all_in_sample():
    # 3 trades: old split floor(3/2)=1 left 2 fake "OOS" trades.
    candles = ("Array.from({length:200},(_,i)=>{const d=new Date(Date.UTC(2026,11,1+Math.floor(i/75),4,0)"
               "+(i%75)*300000);return{t:d.getTime()/1000,o:24000,h:24010,l:23990,c:24000}})")
    r = run_js(f"window.TA.optionsSpreadBacktest({candles},{{instrument:'NIFTY',direction:'bull_put',ivPct:13,"
               "otmSteps:2,widthSteps:2,holdBars:500,stopPctOfMaxLoss:100,targetPctOfCredit:100,capital:100000})")
    assert 1 <= len(r['trades']) < 5
    assert r['inSample']['trades'] == len(r['trades'])
    assert r['oos']['trades'] == 0
    assert r['oosNote'] == 'insufficient trades for OOS'

def test_pages_no_hardcoded_charge_or_premium_range():
    pages = (ROOT / 'cloudflare-site/site/assets/pages.js').read_text()
    assert '₹5,054–8,947' not in pages
    assert 'large fraction of — or larger than' in pages
    assert 'approx ₹61 charges' not in pages and '₹6,100 a day' not in pages
    assert '₹${D.chargePerTrade} charges' in pages
    assert '${(100*D.chargePerTrade).toLocaleString("en-IN")}' in pages

def test_content_length_precheck_both_deploy_files():
    # Behavioural: oversized Content-Length -> 413 before body is read
    # (text() throws if called). Both deploy paths.
    script = """
const h={'Origin':'https://x.dev','Content-Type':'application/json','Content-Length':'99999'};
const req={method:'POST',url:'https://x.dev/api/ai',headers:{get:k=>h[k]??null},
  text:async()=>{throw new Error('body read')}};
const env={NVIDIA_API_KEY:'dummy'};
const a=await (await import('./cloudflare-site/site/functions/api/ai.js')).onRequest({request:req,env});
const w=await (await import('./cloudflare-site/site/_worker.js')).default.fetch(req,env);
console.log(JSON.stringify({ai:a.status,worker:w.status}));
"""
    out = subprocess.run(['node', '--input-type=module', '-e', script],
                         capture_output=True, text=True, timeout=30, cwd=ROOT)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == {'ai': 413, 'worker': 413}
    for f in ['cloudflare-site/site/functions/api/ai.js', 'cloudflare-site/site/_worker.js']:
        s = (ROOT / f).read_text()
        assert 'Number(request.headers.get("Content-Length")) > 16000' in s, f
