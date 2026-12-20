"""Easy wizard guard: 3 steps, ready-made ideas, one-click real-data test.

The wizard must never look like a fake simulator: if real data cannot be
loaded, no test runs and no result is shown. Advanced options still exist
in the closed expander -- nothing was deleted.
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
    card_label,
    data_proof_lines,
    format_trades_table,
    simple_result_lines,
)
from algobot.live_data import LiveDataError
from algobot.runner import check_strategy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "pages", "10_Strategy_Builder.py")


def test_every_easy_template_builds_a_valid_config():
    for template_key in EASY_TEMPLATES:
        for risk_key in EASY_RISK:
            cfg = validate_config(build_easy_config(template_key, risk_key, 5000))
            check_strategy(cfg)  # rules run in the real engine
            assert cfg["risk"]["max_daily_loss"] == 100  # 2% of 5000
            assert cfg["strategy"]["allow_short"] is False


def test_simple_result_says_loss_plainly_in_english():
    lines = simple_result_lines({
        "trades": 10, "net_pnl": -1234.0, "gross_pnl": -934.0,
        "total_costs": 300.0, "win_rate_pct": 40.0, "max_drawdown": -2000.0,
    })
    text = " ".join(lines)
    assert "Loss:" in text and "10 trades" in text and "Charges took" in text
    assert "Before charges" in text
    assert "Putting real money on it would be wrong" in text


def test_simple_result_zero_trades_and_weak_proof():
    assert "No trades happened" in " ".join(simple_result_lines({"trades": 0}))
    lines = simple_result_lines({
        "trades": 4, "net_pnl": 915.0, "gross_pnl": 1150.0,
        "total_costs": 235.0, "win_rate_pct": 75.0, "max_drawdown": -257.0,
    })
    assert "proof is weak" in " ".join(lines)


def test_data_proof_shows_real_source_and_period():
    text = " ".join(data_proof_lines(
        bars=1875, start="2026-11-20 09:15", end="2026-12-18 15:25",
        last_close=25809.05))
    assert "real Nifty 50 prices" in text
    assert "1,875 candles" in text
    assert "2026-12-18" in text and "25,809.05" in text


def _bars(days=5):
    frames = []
    for d in range(days):
        idx = pd.date_range(f"2026-09-{1 + d:02d} 09:15", periods=75, freq="5min")
        closes = [24500.0 + ((i * 7) % 40) - 20 + d * 5 for i in range(75)]
        frames.append(pd.DataFrame(
            [{"open": c - 1, "high": c + 3, "low": c - 3, "close": c, "volume": 1000}
             for c in closes], index=idx))
    return pd.concat(frames)


def _go_to_step3(at):
    at.run()
    assert not at.exception
    at.button(key="easy_tpl_trend").click().run()
    assert not at.exception
    at.button(key="easy_cap_5000").click().run()
    at.button(key="easy_risk_safe").click().run()
    at.button(key="easy_next_2").click().run()
    assert not at.exception
    return at


def test_wizard_three_steps_one_click_test(monkeypatch):
    monkeypatch.setattr(live_data, "fetch_ohlc", lambda ticker, interval, period: _bars())
    at = _go_to_step3(AppTest.from_file(PAGE, default_timeout=60))
    at.button(key="easy_run").click().run()
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Your result, in simple words" in text
    # Data proof sits above the result: real source, candles, period.
    assert "real Nifty 50 prices" in text and "Candles tested" in text
    assert ("Profit:" in text or "Loss:" in text
            or "No trades happened" in text or "No profit, no loss" in text)


def test_wizard_runs_nothing_when_real_data_fails(monkeypatch):
    def _fail(ticker, interval, period):
        raise LiveDataError("network down")

    monkeypatch.setattr(live_data, "fetch_ohlc", _fail)
    at = _go_to_step3(AppTest.from_file(PAGE, default_timeout=60))
    at.button(key="easy_run").click().run()
    assert not at.exception
    errors = " ".join(e.value for e in at.error)
    assert "Could not load real Nifty data, so no test was run" in errors
    text = " ".join(m.value for m in at.markdown)
    # No fake result, no practice-data fallback in the wizard.
    assert "Your result, in simple words" not in text
    assert "Profit:" not in text and "Loss:" not in text


def test_advanced_options_still_exist_hidden_in_expander():
    with open(PAGE, encoding="utf-8") as fh:
        source = fh.read()
    assert "Advanced options" in source
    for marker in ("sb_chart_load", "saved_strategy_picker",
                   "load_new_era_profile", "strategy_builder",
                   "Download strategy JSON"):
        assert marker in source, marker
    # Wizard copy is English now.
    for gone in ("TEST KARO", "simple bhasha", "nakli paisa"):
        assert gone not in source, gone


def test_result_lines_bold_renders_and_won_count_exact():
    lines = simple_result_lines({
        "trades": 24, "net_pnl": -730.0, "gross_pnl": -74.0,
        "total_costs": 656.0, "win_rate_pct": 25.0, "won_trades": 7,
        "max_drawdown": -1078.0})
    text = " ".join(lines)
    assert "**" not in text and "<b>" in text
    assert "7 won" in text and "17 lost" in text and "About" not in text
    proof = " ".join(data_proof_lines(1575, "2026-11-19 09:15",
                                      "2026-12-18 15:25", 25809.05))
    assert "**" not in proof


def test_trade_table_simple_headings_two_decimals():
    trades = pd.DataFrame([{
        "entry_time": "2026-11-20 09:50:00", "exit_time": "2026-11-20 11:00:00",
        "entry_price": 25800.123456, "exit_price": 25850.987654,
        "gross_pnl": 50.864198, "costs": 14.285714, "net_pnl": 36.578484,
        "exit_reason": "kill_switch"}])
    table = format_trades_table(trades)
    assert list(table.columns) == ["Bought at", "Sold at", "Buy price",
        "Sell price", "Before charges (₹)", "Charges (₹)",
        "Final profit/loss (₹)", "Why it closed"]
    assert table.iloc[0]["Final profit/loss (₹)"] == 36.58
    assert table.iloc[0]["Why it closed"] == "kill switch"
    assert table.iloc[0]["Bought at"] == "2026-11-20 09:50"


def test_card_title_on_its_own_line():
    # A single newline in a Streamlit button label renders as a space,
    # which stuck the card title and its line together. The label must
    # carry a blank line so the title is its own paragraph.
    for choice in list(EASY_TEMPLATES.values()) + list(EASY_RISK.values()):
        label = card_label(choice["title"], choice["line"])
        title_part, _, line_part = label.partition("\n\n")
        assert title_part == f"**{choice['title']}**"
        assert line_part == choice["line"]
    # The page must use the helper for both card rows, not a bare newline.
    with open(PAGE, encoding="utf-8") as fh:
        source = fh.read()
    assert "card_label(choice['title'], choice['line'])" in source
    assert "card_label(risk['title'], risk['line'])" in source
    assert "{choice['title']}\\n{choice['line']}" not in source
    assert "{risk['title']}\\n{risk['line']}" not in source


def test_card_buttons_show_title_above_line_in_app():
    at = AppTest.from_file(PAGE, default_timeout=60)
    at.run()
    assert not at.exception
    for key, choice in EASY_TEMPLATES.items():
        label = at.button(key=f"easy_tpl_{key}").label
        assert label == card_label(choice["title"], choice["line"]), label
    at.button(key="easy_tpl_trend").click().run()
    assert not at.exception
    for key, risk in EASY_RISK.items():
        label = at.button(key=f"easy_risk_{key}").label
        assert label == card_label(risk["title"], risk["line"]), label
