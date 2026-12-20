"""Guard: Live Markets chart Streamlit cache race me crash na ho.

20 Dec 2026: PR #58 (zoomable=False) merge ke ~8 min baad live page
TypeError se crash hua — naya page file chal gaya, lekin cached purana
algobot.charts module bina zoomable param ke raha. Ye tests usi race
ko pakadte hain: purane signature par fallback render, naye par zoom
lock barkarar, aur page ke call kwargs asal signature se match.
"""
import ast
import inspect
import json
from pathlib import Path

import pandas as pd

from algobot import charts
from algobot.chart_compat import call_candlestick

PAGE = Path(__file__).resolve().parents[1] / "pages" / "22_Live_Markets.py"


def _old_candlestick(df, height=340, max_bars=400, volume=True,
                     interval_minutes=None):
    """PR #58 se pehle wala cached signature (zoomable nahi hai)."""
    return {"height": height, "max_bars": max_bars, "volume": volume,
            "interval_minutes": interval_minutes}


def _new_candlestick(df, height=340, max_bars=400, volume=True,
                     interval_minutes=None, zoomable=True):
    return {"height": height, "zoomable": zoomable}


def test_fallback_old_cached_module_renders_without_zoomable():
    out = call_candlestick(_old_candlestick, object(), height=430,
                           max_bars=240, volume=True, zoomable=False)
    assert out == {"height": 430, "max_bars": 240, "volume": True,
                   "interval_minutes": None}


def test_zoom_lock_passed_through_when_supported():
    out = call_candlestick(_new_candlestick, object(), height=430,
                           max_bars=240, volume=True, zoomable=False)
    assert out["zoomable"] is False


def test_var_keyword_fn_keeps_all_kwargs():
    def fn(df, **kwargs):
        return kwargs
    assert call_candlestick(fn, object(), zoomable=False) == {
        "zoomable": False}


def test_real_candlestick_via_helper_stays_domain_locked():
    idx = pd.date_range("2026-12-18 11:30", periods=240, freq="1min")
    close = [25800.0 + (i % 7) for i in range(240)]
    df = pd.DataFrame(
        {"open": close, "high": [c + 2 for c in close],
         "low": [c - 2 for c in close], "close": close,
         "volume": [100] * 240}, index=idx)
    chart = call_candlestick(charts.candlestick, df, height=430,
                             max_bars=240, volume=True, zoomable=False)
    spec = json.dumps(chart.to_dict())
    assert "domainRaw" not in spec
    assert '"bind": "scales"' not in spec


def test_page_calls_match_candlestick_signature():
    """Page ke har chart call ke kwargs asal signature me hone chahiye,
    aur bare candlestick(...) call bilkul nahi — sab helper se jayein,
    taaki cached purana module kabhi TypeError na de."""
    tree = ast.parse(PAGE.read_text(encoding="utf-8"))
    allowed = set(inspect.signature(charts.candlestick).parameters)
    helper_calls = 0
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func,
                                                            ast.Name):
            continue
        assert node.func.id != "candlestick", (
            "bare candlestick() call page me hai; call_candlestick use karo")
        if node.func.id == "call_candlestick":
            helper_calls += 1
            kwargs = {kw.arg for kw in node.keywords if kw.arg}
            assert kwargs <= allowed, kwargs - allowed
            assert "zoomable" in kwargs
    assert helper_calls == 3
