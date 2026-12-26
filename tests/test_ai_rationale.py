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

def test_parse_rationale_check_valid():
    r = run_js("window.TA.parseRationaleCheck({verdict:'matches',explanation:'RSI is 38 and trend is up per SMA20>SMA50'})")
    assert r['verdict'] == 'matches'
    assert r['explanation'].startswith('RSI')

def test_parse_rationale_check_rejects_bad_verdict():
    assert run_js("window.TA.parseRationaleCheck({verdict:'good',explanation:'x'})") is None
    assert run_js("window.TA.parseRationaleCheck({verdict:'win',explanation:'x'})") is None

def test_parse_rationale_check_rejects_missing_explanation():
    assert run_js("window.TA.parseRationaleCheck({verdict:'matches'})") is None
    assert run_js("window.TA.parseRationaleCheck({verdict:'matches',explanation:''})") is None
    assert run_js("window.TA.parseRationaleCheck({verdict:'matches',explanation:'   '})") is None

def test_parse_rationale_check_truncates_long_explanation():
    long = "x" * 500
    r = run_js(f"window.TA.parseRationaleCheck({{verdict:'unclear',explanation:'{long}'}})")
    assert len(r['explanation']) == 300

def test_is_rationale_candidate_both_deploy_files():
    """Both ai.js and _worker.js must define isRationaleCandidate with the same shape check."""
    for f in ['cloudflare-site/site/functions/api/ai.js', 'cloudflare-site/site/_worker.js']:
        s = (ROOT / f).read_text()
        assert 'function isRationaleCandidate' in s, f
        assert '"matches"' in s and '"mismatch"' in s and '"unclear"' in s, f
        # Behavioural: extract validator + extractor and run them.
        fn = s[s.index('function isRationaleCandidate'):s.index('async function aiApi')]
        script = (fn +
            "\nconst a='prose {1,2} {\"verdict\":\"mismatch\",\"explanation\":\"SMA20 below SMA50\"} done';"
            "\nconst bad='{\"verdict\":\"win\",\"explanation\":\"sure\"}';"
            "\nconsole.log(JSON.stringify({good:JSON.parse(extractBalancedJson(a,isRationaleCandidate)),"
            "bad:extractBalancedJson(bad,isRationaleCandidate)}));")
        out = subprocess.run(['node', '-e', script], capture_output=True, text=True, timeout=30)
        assert out.returncode == 0, out.stderr
        r = json.loads(out.stdout)
        assert r['good']['verdict'] == 'mismatch', r
        assert r['bad'] is None, r

def test_ai_js_has_rationale_mode():
    for f in ['cloudflare-site/site/functions/api/ai.js', 'cloudflare-site/site/_worker.js']:
        s = (ROOT / f).read_text()
        assert 'rationaleMode' in s, f
        assert 'rationalePrompt' in s, f
        assert 'extractBalancedJson(answer, isRationaleCandidate)' in s, f
        assert 'Do NOT predict' in s, f
    # UI wiring present, NIFTY-only fallback honest
    pages = (ROOT / 'cloudflare-site/site/assets/pages.js').read_text()
    app = (ROOT / 'cloudflare-site/site/assets/app.js').read_text()
    assert 'id="csRationale"' in pages and 'id="csReasonBtn"' in pages
    assert 'mode: "rationale"' in app and 'NIFTY-only' in app
    assert 'parseRationaleCheck' in app and 'marketSummary' in app

def test_json_modes_bypass_word_cap_and_rationale_button_disables():
    """DeepSeek review: compliance/rationale JSON must not hit the 120-word
    chat cap (verbose compliance could 502); rationale button must not
    double-fire while the AI call is in flight."""
    for f in ['cloudflare-site/site/functions/api/ai.js', 'cloudflare-site/site/_worker.js']:
        s = (ROOT / f).read_text()
        assert 'const jsonMode = strategyMode || complianceMode || rationaleMode || validatorMode;' in s, f
        assert 'parseAiBody(raw, jsonMode)' in s, f
        assert 'extractAiAnswer(parsed.json, jsonMode)' in s, f
        assert 'parseAiBody(raw, strategyMode)' not in s, f
    app = (ROOT / 'cloudflare-site/site/assets/app.js').read_text()
    handler = app[app.index('$("csReasonBtn").onclick'):app.index('backtest() {')]
    assert 'btn.disabled = true;' in handler
    assert 'finally {\n        btn.disabled = false;' in handler
