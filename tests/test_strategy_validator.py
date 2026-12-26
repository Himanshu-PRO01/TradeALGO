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

GOOD = "{trades:Array(40),net:500,oos:{trades:16,net:200},worst:-1000}"

def test_validate_passes_all_gates():
    r = run_js(f"window.TA.validateStrategy({GOOD},10000,4000)")
    assert r['pass'] is True and all(g['ok'] for g in r['gates']) and len(r['gates']) == 5

def test_validate_fails_closed_each_gate():
    cases = [
        "{trades:Array(10),net:500,oos:{trades:16,net:200},worst:-1000}",   # few trades
        "{trades:Array(40),net:-5,oos:{trades:16,net:200},worst:-1000}",    # net negative
        "{trades:Array(40),net:500,oos:{trades:16,net:-1},worst:-1000}",    # OOS negative
        "{trades:Array(40),net:500,oos:{trades:16,net:200},worst:-9000}",   # drawdown
    ]
    for c in cases:
        assert run_js(f"window.TA.validateStrategy({c},10000,4000)")['pass'] is False, c
    # capital fit gate
    assert run_js(f"window.TA.validateStrategy({GOOD},10000,9000)")['pass'] is False

def test_parse_validator_suggestion_clamps_and_rejects():
    r = run_js("window.TA.parseValidatorSuggestion({field:'otmSteps',newValue:99,reason:'further OTM'})")
    assert r == {'field': 'otmSteps', 'newValue': 4, 'reason': 'further OTM'}
    assert run_js("window.TA.parseValidatorSuggestion({field:'direction',newValue:1,reason:'x'})") is None
    assert run_js("window.TA.parseValidatorSuggestion({field:'ivPct',newValue:'high',reason:'x'})") is None
    assert run_js("window.TA.parseValidatorSuggestion({field:'ivPct',newValue:20,reason:''})") is None

def test_validator_mode_both_deploy_files():
    for f in ['cloudflare-site/site/functions/api/ai.js', 'cloudflare-site/site/_worker.js']:
        s = (ROOT / f).read_text()
        assert 'function isValidatorCandidate' in s, f
        assert 'validatorMode' in s and 'validatorPrompt' in s, f
        assert 'complianceMode || rationaleMode || validatorMode' in s, f

def test_validator_ui_wired():
    pages = (ROOT / 'cloudflare-site/site/assets/pages.js').read_text()
    app = (ROOT / 'cloudflare-site/site/assets/app.js').read_text()
    assert 'id="valBtn"' in pages and 'Strategy Validator' in pages
    assert 'mode:"validate"' in app and 'parseValidatorSuggestion' in app
    assert 'OOS did not improve' in app  # honest rejection path
