import json, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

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


def test_compliance_split_hard_vs_ai_violations():
    # F3: deterministic blocks aur LLM-flagged concerns alag dikhne chahiye,
    # taaki hallucinated AI violation real rule block jaisa na lage.
    for f in ['cloudflare-site/site/functions/api/ai.js','cloudflare-site/site/_worker.js']:
        s=(ROOT/f).read_text()
        assert 'hardViolations: hardViolations.slice(0, 6), aiViolations' in s, f
        assert 'aiViolations: []' in s, f  # deterministic fallback: AI list empty
        assert '.filter(v => !hardViolations.includes(v))' in s, f  # no double-listing
    app=(ROOT/'cloudflare-site/site/assets/app.js').read_text()
    assert 'Blocked by rule' in app and 'AI flagged' in app
    assert 'c.hardViolations' in app and 'c.aiViolations' in app
