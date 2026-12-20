"""Easy wizard guard: 3 step, ready templates, ek click test, simple result.

Advanced options delete nahi hue -- band expander me hain, ye bhi check hota hai.
"""
import os

import pandas as pd
from streamlit.testing.v1 import AppTest

import algobot.live_data as live_data
from algobot.config import validate_config
from algobot.easy_strategy import (
    EASY_RISK,
    EASY_TEMPLATES,
    build_easy_config,
    simple_result_lines,
)
from algobot.runner import check_strategy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "pages", "10_Strategy_Builder.py")


def test_every_easy_template_builds_a_valid_config():
    for template_key in EASY_TEMPLATES:
        for risk_key in EASY_RISK:
            cfg = validate_config(build_easy_config(template_key, risk_key, 5000))
            check_strategy(cfg)  # rules asal engine me chalte hain
            assert cfg["risk"]["max_daily_loss"] == 100  # 5000 ka 2%
            assert cfg["strategy"]["allow_short"] is False


def test_simple_result_says_loss_plainly():
    lines = simple_result_lines({
        "trades": 10, "net_pnl": -1234.0, "total_costs": 300.0,
        "win_rate_pct": 40.0, "max_drawdown": -2000.0,
    })
    text = " ".join(lines)
    assert "Loss hua" in text and "10 trades" in text and "Charges" in text
    assert "Asli paisa lagana galat hoga" in text


def test_simple_result_zero_trades_and_weak_proof():
    assert "Koi trade nahi hua" in " ".join(simple_result_lines({"trades": 0}))
    lines = simple_result_lines({
        "trades": 4, "net_pnl": 915.0, "total_costs": 235.0,
        "win_rate_pct": 75.0, "max_drawdown": -257.0,
    })
    assert "saboot kamzor" in " ".join(lines)


def _bars(days=5):
    frames = []
    for d in range(days):
        idx = pd.date_range(f"2026-09-{1 + d:02d} 09:15", periods=75, freq="5min")
        closes = [24500.0 + ((i * 7) % 40) - 20 + d * 5 for i in range(75)]
        frames.append(pd.DataFrame(
            [{"open": c - 1, "high": c + 3, "low": c - 3, "close": c, "volume": 1000}
             for c in closes], index=idx))
    return pd.concat(frames)


def test_wizard_three_steps_one_click_test(monkeypatch):
    monkeypatch.setattr(live_data, "fetch_ohlc", lambda ticker, interval, period: _bars())
    at = AppTest.from_file(PAGE, default_timeout=60)
    at.run()
    assert not at.exception
    # Step 1: template cards bade button me
    at.button(key="easy_tpl_trend").click().run()
    assert not at.exception
    # Step 2: paisa + risk, phir aage
    at.button(key="easy_cap_5000").click().run()
    at.button(key="easy_risk_safe").click().run()
    at.button(key="easy_next_2").click().run()
    assert not at.exception
    # Step 3: ek click test, result simple bhasha me
    at.button(key="easy_run").click().run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Result simple bhasha me" in text
    assert ("Profit hua" in text or "Loss hua" in text
            or "Koi trade nahi hua" in text or "Na profit" in text)


def test_advanced_options_still_exist_hidden_in_expander():
    with open(PAGE, encoding="utf-8") as fh:
        source = fh.read()
    assert "Advanced options" in source
    # Purani cheezein delete nahi hui
    for marker in ("sb_chart_load", "saved_strategy_picker",
                   "load_new_era_profile", "strategy_builder",
                   "Download strategy JSON"):
        assert marker in source, marker
