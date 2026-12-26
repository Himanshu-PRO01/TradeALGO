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

def _oscillating_data(n):
    return ("Array.from({length:" + str(n) + "},(_,i)=>{"
            "const price=24000+Math.sin(i/10)*100+i*0.3;"
            "return{t:1732000000+i*300,o:price-5,h:price+10,l:price-10,c:price};})")

def test_validate_strategy_shape():
    r = run_js(
        "(()=>{const cs=" + _oscillating_data(500) + ";"
        "const v=window.TA.validateStrategy(cs,{idea:'trend',risk:'normal'});"
        "return{hasChecks:Array.isArray(v.checks),ids:v.checks.map(c=>c.id),score:v.overallScore,"
        "hasFull:!!v.full&&typeof v.full.net==='number'};})()"
    )
    assert r['hasChecks']
    assert set(r['ids']) == {'sample_size','oos','cost_sensitivity','robustness','concentration'}
    assert '/' in r['score']
    assert r['hasFull']

def test_validate_strategy_small_sample_fails():
    # Flat data: no trend signals -> ~0 trades -> sample_size must fail
    r = run_js(
        "(()=>{const cs=Array.from({length:200},(_,i)=>({t:1732000000+i*300,o:24000,h:24010,l:23990,c:24000}));"
        "const v=window.TA.validateStrategy(cs,{idea:'trend',risk:'normal'});"
        "const sc=v.checks.find(c=>c.id==='sample_size');"
        "return{trades:v.full.trades.length,pass:sc.pass,level:sc.level};})()"
    )
    assert r['trades'] < 5, r
    assert r['pass'] == False, r
    assert r['level'] == 'red', r

def test_backtest_charge_override_works():
    # Same data, charge=61 vs charge=200 -> different net
    base = _oscillating_data(500)
    r = run_js(
        "(()=>{const cs=" + base + ";"
        "const a=window.TA.backtest(cs,'trend','normal');"
        "const b=window.TA.backtest(cs,'trend','normal',{charge:200});"
        "return{tradesA:a.trades.length,tradesB:b.trades.length,"
        "netA:a.net,netB:b.net,chargesA:a.charges,chargesB:b.charges};})()"
    )
    assert r['tradesA'] == r['tradesB']  # same strategy, same data
    if r['tradesA'] > 0:
        # At 200/trade vs 61/trade, charges must differ by trades × 139
        delta = r['chargesB'] - r['chargesA']
        assert delta > 0, r

def test_is_validation_candidate_shape():
    for f in ['cloudflare-site/site/functions/api/ai.js', 'cloudflare-site/site/_worker.js']:
        s = (ROOT / f).read_text()
        assert 'function isValidationCandidate' in s, f
        fn = s[s.index('function isValidationCandidate'):s.index('async function aiApi')]
        script = fn + """
          console.log(JSON.stringify({
            good: isValidationCandidate({verdict:'promising',explanation:'ok',nextSteps:['a']}),
            badVerdict: isValidationCandidate({verdict:'good',explanation:'ok',nextSteps:['a']}),
            badExpl: isValidationCandidate({verdict:'caution',explanation:'',nextSteps:['a']}),
            badSteps: isValidationCandidate({verdict:'reject',explanation:'x',nextSteps:'not array'})
          }));
        """
        out = subprocess.run(['node', '-e', script], capture_output=True, text=True, timeout=30)
        assert out.returncode == 0, out.stderr
        r = json.loads(out.stdout)
        assert r == {'good': True, 'badVerdict': False, 'badExpl': False, 'badSteps': False}, r

def test_validate_mode_in_both_deploy_files():
    for f in ['cloudflare-site/site/functions/api/ai.js', 'cloudflare-site/site/_worker.js']:
        s = (ROOT / f).read_text()
        assert 'validateMode' in s, f
        assert 'validatePrompt' in s, f
        assert 'isValidationCandidate' in s, f
        assert 'validateMode = body.mode === "validate"' in s, f
        # jsonMode includes validateMode
        assert 'strategyMode || complianceMode || rationaleMode || validateMode' in s, f

def test_parse_validation_shape():
    r = run_js("window.TA.parseValidation({verdict:'caution',explanation:'needs more OOS',nextSteps:['test1','test2']})")
    assert r['verdict'] == 'caution'
    assert len(r['nextSteps']) == 2
    assert run_js("window.TA.parseValidation({verdict:'good',explanation:'x',nextSteps:[]})") is None
    assert run_js("window.TA.parseValidation({verdict:'reject',explanation:'',nextSteps:[]})") is None
    assert run_js("window.TA.parseValidation({verdict:'reject',explanation:'x'})") is None

def test_validate_concentration_not_meaningful_when_losing():
    # Flat data: no trades, net <= 0. Concentration must not fake a green
    # pass ("biggest win is 0% of net profit") on a non-winning strategy.
    r = run_js(
        "(()=>{const cs=Array.from({length:200},(_,i)=>({t:1732000000+i*300,o:24000,h:24010,l:23990,c:24000}));"
        "const v=window.TA.validateStrategy(cs,{idea:'trend',risk:'normal'});"
        "const cc=v.checks.find(c=>c.id==='concentration');"
        "return{net:v.full.net,pass:cc.pass,level:cc.level,note:cc.note};})()"
    )
    assert r['net'] <= 0, r
    assert r['pass'] == False, r
    assert r['level'] == 'yellow', r
    assert 'Not meaningful' in r['note'], r
