import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "strategies"))
import paper_1000_lab as lab


def make_day(closes):
    start = datetime(2026, 12, 21, 9, 15)
    return [{"dt": start + timedelta(minutes=5 * i), "open": c,
             "high": c + 2, "low": c - 2, "close": c}
            for i, c in enumerate(closes)]


def test_charges_deducted_and_breakeven():
    assert lab.CHARGE_ROUNDTRIP + lab.SLIPPAGE_POINTS == 61.0
    trades = [{"date": "2026-12-21", "net_rs_1unit": -61.0, "gross_points": 0.0}]
    s = lab.summarise(trades)
    assert s["net_expectancy_rs"] == -61.0


def test_entry_is_next_bar_no_lookahead():
    # Flat, then a jump: ORB signal can only fill at the bar after the close
    # that broke the range, never at the breakout bar's own open.
    closes = [100.0] * 10 + [120.0] * 40
    day = make_day(closes)
    trade = lab.run_day(day, lab.sig_orb)
    assert trade is not None
    assert trade["entry_time"] > "10:00"  # breakout close 10:05 -> entry 10:10
    assert trade["entry"] == 120.0


def test_no_strategy_promotable_without_gates():
    day = make_day([100.0 + i * 0.1 for i in range(75)])
    bars = []
    for d in range(10):
        for b in day:
            bb = dict(b)
            bb["dt"] = b["dt"] + timedelta(days=d)
            bars.append(bb)
    report = lab.evaluate(bars)
    assert all(not v["promotable"] for v in report["strategies"].values())
    assert report["champion"] is None
    assert "FAIL" in report["capital_fit"]
