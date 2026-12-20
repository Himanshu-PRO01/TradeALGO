"""Guard tests: 20 Dec testing bugs (Backtest 0 trades/crash, LTP mismatch,
chart half-empty axis, sidebar truncation, Paper empty-state confusion)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(p):
    return (ROOT / p).read_text(encoding="utf-8")


def test_backtest_defaults_trade_and_fix_uses_on_click():
    src = _read("pages/05_Backtest.py")
    # Default max position must not block the first run (qty 10 x Nifty > 50k).
    assert 'key="max_position"' in src
    assert "value=50000" not in src
    # One-click fix must write widget keys from on_click, not page body.
    assert "on_click=_fix_pos_limit" in src
    body = src.split("btn_fix_pos_limit")[1][:200]
    assert 'st.session_state["quantity"]' not in body


def test_live_markets_ltp_matches_chart_tail_when_closed():
    src = _read("pages/22_Live_Markets.py")
    assert 'bars["close"].iloc[-1]' in src
    assert "Last candle (IST)" in src


def test_candlestick_x_domain_is_data_range():
    src = _read("algobot/charts.py")
    assert "_exact_time_scale" in src and "nice=False" in src and "padding=0" in src


def test_sidebar_labels_wrap_not_truncate():
    for p in ("algobot/ui.py", "Trading_Desk.py"):
        src = _read(p)
        assert "Sidebar labels final" in src, p
        assert "text-overflow:clip !important" in src


def test_paper_empty_state_not_contradictory():
    src = _read("pages/15_Paper_Trading.py")
    assert "90-Day Paper Record alag hai" in src
    assert "cumulative ek saath jump" in src
