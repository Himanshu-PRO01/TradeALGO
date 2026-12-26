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

def test_options_backtest_stt_on_gross_sell_legs():
    # Flat spot, one spread: charges must include STT on gross sell legs
    # (short entry + long exit), not net credit. Brokerage alone is 80;
    # buggy net-spread version charged ~85 total, fixed version >95.
    candles="Array.from({length:400},(_,i)=>{const d=new Date(Date.UTC(2026,11,1+Math.floor(i/75),4,0)+(i%75)*300000);return{t:d.getTime()/1000,o:24000,h:24010,l:23990,c:24000}})"
    r=run_js(f"window.TA.optionsSpreadBacktest({candles},{{instrument:'NIFTY',direction:'bull_put',ivPct:13,otmSteps:2,widthSteps:2,holdBars:10,stopPctOfMaxLoss:100,targetPctOfCredit:100,capital:100000}})")
    assert r['trades'], "expected at least one synthetic trade"
    t=r['trades'][0]
    assert t['charges']>95, f"gross-leg STT missing, charges={t['charges']}"
    assert t['charges']<160
    assert r['inSample']['trades']+r['oos']['trades']==len(r['trades'])

def test_parse_ai_strategy_whitespace_name_rejected():
    assert run_js("window.TA.parseAiStrategy({name:'   ',direction:'bull_put'})") is None

def test_next_expiry_lot_no_hardcoded_date():
    # Dec 2026: SENSEX next expiry is in Dec (lot 20) before Jan 2027 (25)
    r=run_js("window.TA.nextExpiryISO('SENSEX', Date.UTC(2026,11,26,6,0))")
    assert r>="2026-12-26" and r<="2027-01-07"
    for f in ['cloudflare-site/site/assets/engine.js','cloudflare-site/site/assets/app.js']:
        assert '2027-01-07' not in (ROOT/f).read_text()

def test_ai_json_extraction_balanced_brace():
    # Codex #93: non-greedy regex truncated strategy when rationale had
    # a brace pair like {1,2}. Balanced scan must parse the whole object.
    for f in ['cloudflare-site/site/functions/api/ai.js','cloudflare-site/site/_worker.js']:
        s=(ROOT/f).read_text()
        assert 'extractBalancedJson(answer, isStrategyCandidate)' in s, f
        assert 'answer.match(/\\{[\\s\\S]*\\}/)' not in s
        fn=s[s.index('function extractBalancedJson'):s.index('async function aiApi')]
        script=(fn+"\nconst a='Here: {\"name\":\"x\",\"rationale\":\"use {1,2} lots, stop {fast}\"} done';"
                "\nconsole.log(JSON.stringify(JSON.parse(extractBalancedJson(a))));")
        out=subprocess.run(['node','-e',script],capture_output=True,text=True,timeout=30)
        assert out.returncode==0, out.stderr
        import json as _j; r=_j.loads(out.stdout)
        assert r['name']=='x' and '{1,2}' in r['rationale'], r

def test_ai_json_extraction_skips_prose_braces():
    # Codex #95: prose brace pair before JSON must not be extracted.
    for f in ['cloudflare-site/site/functions/api/ai.js','cloudflare-site/site/_worker.js']:
        s=(ROOT/f).read_text()
        fn=s[s.index('function extractBalancedJson'):s.index('async function aiApi')]
        script=(fn+"\nconst a='Use range {1,2}. {\"name\":\"x\",\"rationale\":\"ok\"} done';"
                "\nconsole.log(JSON.stringify(JSON.parse(extractBalancedJson(a))));")
        out=subprocess.run(['node','-e',script],capture_output=True,text=True,timeout=30)
        assert out.returncode==0, out.stderr
        import json as _j; r=_j.loads(out.stdout)
        assert r['name']=='x', r

def test_practice_hero_renders_charge_not_literal_template():
    # B8: hero text was double-quoted, so ${D.chargePerTrade} rendered literally.
    data=(ROOT/'cloudflare-site/site/assets/data.js').read_text()
    pages=(ROOT/'cloudflare-site/site/assets/pages.js').read_text()
    script=("global.window={TA:{signed:n=>String(n)}};\n"+data+"\n"+pages+
            "\nconsole.log(window.TA_PAGES.practice())")
    out=subprocess.run(['node','-e',script],capture_output=True,text=True,timeout=30)
    assert out.returncode==0, out.stderr
    assert '${D.' not in out.stdout, "practice page renders literal template placeholder"
    assert '₹61 per round trip' in out.stdout

def test_nifty_api_timeout_and_method_check_both_deploy_files():
    # W1/W2: Yahoo fetch must abort instead of hanging; POST gets 405.
    for f in ['cloudflare-site/site/_worker.js','cloudflare-site/site/functions/api/nifty.js']:
        s=(ROOT/f).read_text()
        assert 'AbortController' in s and 'signal: ctrl.signal' in s and '8000' in s, f
        assert 'Method not allowed' in s and '405' in s, f


def test_ai_json_prefers_final_strategy_over_schema_example():
    # Codex #96: a fenced schema example before the real strategy must not win.
    for f in ['cloudflare-site/site/functions/api/ai.js',
              'cloudflare-site/site/_worker.js']:
        s = (ROOT / f).read_text()
        fn = s[s.index('function isStrategyCandidate'):s.index('async function aiApi')]
        script = (fn +
          "\nconst a='Schema example: ```json {\"name\":\"string\",\"direction\":\"bull_put\",\"otmSteps\":2} ```"
          " Actual: ```json {\"name\":\"Real\",\"direction\":\"bear_call\",\"otmSteps\":3,\"ivPct\":13} ```';" +
          "\nconsole.log(JSON.stringify(JSON.parse(extractBalancedJson(a,isStrategyCandidate))));")
        out = subprocess.run(['node', '-e', script], capture_output=True, text=True, timeout=30)
        assert out.returncode == 0, out.stderr
        r = json.loads(out.stdout)
        assert r['name'] == 'Real' and r['direction'] == 'bear_call', r


def test_ai_json_rejects_placeholder_name_string():
    for f in ['cloudflare-site/site/functions/api/ai.js','cloudflare-site/site/_worker.js']:
        s=(ROOT/f).read_text(); fn=s[s.index('function isStrategyCandidate'):s.index('async function aiApi')]
        script=(fn+"\nconst a='{\"name\":\"Real\",\"direction\":\"bull_put\",\"otmSteps\":2} example {\"name\":\"string\",\"direction\":\"bull_put\",\"otmSteps\":2}';"
          "\nconsole.log(JSON.stringify(JSON.parse(extractBalancedJson(a,isStrategyCandidate))));")
        out=subprocess.run(['node','-e',script],capture_output=True,text=True,timeout=30)
        assert out.returncode==0,out.stderr
        assert json.loads(out.stdout)['name']=='Real'

def _compliance_fn(f):
    s=(ROOT/f).read_text()
    return s[s.index('function isComplianceCandidate'):s.index('async function aiApi')]

def test_compliance_deterministic_guard_both_deploy_files():
    # Coach, not oracle: hard rules fail closed in code, dono deploy files me.
    for f in ['cloudflare-site/site/functions/api/ai.js','cloudflare-site/site/_worker.js']:
        s=(ROOT/f).read_text()
        assert 'complianceMode' in s and 'deterministicComplianceViolations' in s, f
        assert 'no prediction' in s and 'never predict' in s.lower(), f
        script=(_compliance_fn(f)+
          "\nconst bad=normalizeComplianceInput({rules:{dailyMaxLoss:300,maxTradesPerDay:1},"
          "account:{pnlToday:-280,tradesToday:1,isExpiryDay:true},"
          "trade:{description:'bull put',maxLoss:100,averagingDown:true}});"
          "\nconst ok=normalizeComplianceInput({rules:{dailyMaxLoss:300},account:{pnlToday:0,tradesToday:0},"
          "trade:{description:'bull put',maxLoss:100}});"
          "\nconsole.log(JSON.stringify({bad:deterministicComplianceViolations(bad),"
          "ok:deterministicComplianceViolations(ok)}));")
        out=subprocess.run(['node','-e',script],capture_output=True,text=True,timeout=30)
        assert out.returncode==0,out.stderr
        r=json.loads(out.stdout)
        joined=' '.join(r['bad']).lower()
        assert 'daily cap' in joined and 'trade limit' in joined, r
        assert 'expiry' in joined and 'averaging' in joined, r
        assert r['ok']==[], r

def test_compliance_candidate_shape_and_ui_buttons():
    for f in ['cloudflare-site/site/functions/api/ai.js','cloudflare-site/site/_worker.js']:
        script=(_compliance_fn(f)+
          "\nconsole.log(JSON.stringify({"
          "good:isComplianceCandidate({allowed:false,violations:['x'],reason:'r'}),"
          "badAllowed:isComplianceCandidate({allowed:'yes',violations:[],reason:'r'}),"
          "badViolations:isComplianceCandidate({allowed:true,violations:'none',reason:'r'})}));")
        out=subprocess.run(['node','-e',script],capture_output=True,text=True,timeout=30)
        assert out.returncode==0,out.stderr
        r=json.loads(out.stdout)
        assert r=={'good':True,'badAllowed':False,'badViolations':False}, r
    pages=(ROOT/'cloudflare-site/site/assets/pages.js').read_text()
    app=(ROOT/'cloudflare-site/site/assets/app.js').read_text()
    assert 'complianceCard("j")' in pages and 'complianceCard("p")' in pages
    assert 'bindCompliance("j")' in app and 'bindCompliance("p")' in app
    assert 'mode: "compliance"' in app and 'does <b>not</b> predict' in pages


def test_ai_transient_5xx_falls_through_to_next_model():
    # Transient upstream 500/502/504 must try next model, not abort with 502.
    for f in ['cloudflare-site/site/functions/api/ai.js','cloudflare-site/site/_worker.js']:
        s=(ROOT/f).read_text()
        assert '[400, 404, 410, 422, 500, 502, 503, 504].includes(r.status)' in s, f


def test_ai_strategy_mode_bypasses_120_word_cap():
    # Verbose strategy reply: JSON after >120 words must survive extraction
    # in strategy mode; normal mode cap still applies.
    for f in ['cloudflare-site/site/functions/api/ai.js','cloudflare-site/site/_worker.js']:
        s=(ROOT/f).read_text()
        assert 'extractAiAnswer(parsed.json, strategyMode)' in s, f
        assert 'parseAiBody(raw, strategyMode)' in s, f
        fn=s[s.index('function textFromAiValue'):s.index('async function aiApi')]
        script=(fn+
          "\nconst filler=Array(170).fill('word').join(' ');"
          "\nconst body=JSON.stringify({choices:[{message:{content:filler+' {\"name\":\"Real\",\"direction\":\"bull_put\",\"otmSteps\":2}'}}]});"
          "\nconst a=extractAiAnswer(JSON.parse(body), true);"
          "\nconst strat=JSON.parse(extractBalancedJson(a,isStrategyCandidate));"
          "\nconst capped=extractAiAnswer(JSON.parse(body));"
          "\nconsole.log(JSON.stringify({name:strat.name,cappedWords:capped.split(/\\s+/).length}));")
        out=subprocess.run(['node','-e',script],capture_output=True,text=True,timeout=30)
        assert out.returncode==0,out.stderr
        r=json.loads(out.stdout)
        assert r['name']=='Real' and r['cappedWords']<=121, r
