"""Expiry-week paper strategy: discipline pins, not profit claims.

Candidate #142 was +Rs 915 on 4 walk-forward trades -- luck-sized,
and measured with a 09:45 entry reading the 10:15 close
(look-ahead). Entry is 10:15 now; the corrected re-measurement is
pinned in tests/test_lookahead_guard.py. These tests pin the risk
rules (1 trade/day, Rs 300 cap, expiry day never, Rs 200-300
profit lock) and the daily record mechanics so forward paper
evidence stays honest. Nothing here asserts profit.
"""
import csv

import pandas as pd
import pytest

from algobot.expiry_week_paper import (
    BACKTEST_WALK_FORWARD,
    load_expiry_week_config,
    record_expiry_week_day,
)
from algobot.nifty_spread import backtest_nifty_spread


def _day_bars(date: str, start: float = 25800.0, step: float = 2.0):
    """One rising 5-minute session, 09:15-15:25."""
    idx = pd.date_range(f"{date} 09:15", periods=75, freq="5min")
    closes = [start + step * i for i in range(len(idx))]
    return pd.DataFrame({
        "open": [c - step / 2 for c in closes],
        "high": [c + 3 for c in closes],
        "low": [c - 3 for c in closes],
        "close": closes,
        "volume": [0] * len(idx),
    }, index=idx)


def test_config_matches_owner_discipline():
    cfg = load_expiry_week_config()
    assert cfg.signal_mode == "expiry_week"
    assert cfg.capital == 10000          # paper scale, not real Rs 1,000
    assert cfg.lot_size == 65
    assert cfg.max_trades_per_day == 1
    assert cfg.max_daily_loss_rupees == 300
    assert cfg.per_trade_stop_rupees == 200
    assert 200 <= cfg.daily_profit_lock_rupees <= 300
    assert cfg.skip_expiry_day is True
    # 10:15, not 09:45: first-hour signal 10:15 close tak padhta hai.
    assert cfg.entry_start == "10:15" and cfg.entry_end == "11:30"
    # Stop + naked-leg charges must fit inside the daily cap.
    assert cfg.per_trade_stop_rupees + 70 <= cfg.max_daily_loss_rupees


def test_backtest_claim_stays_honest():
    # The quoted result must keep its small sample attached, and
    # its pre-correction (look-ahead) label must not fall off.
    assert BACKTEST_WALK_FORWARD["trades"] == 4
    assert "not evidence" in BACKTEST_WALK_FORWARD["verdict"]
    assert BACKTEST_WALK_FORWARD["look_ahead_corrected"] is True
    assert BACKTEST_WALK_FORWARD["net_pnl"] < 0  # corrected sach


def test_expiry_tuesday_never_trades():
    cfg = load_expiry_week_config()
    tuesday = _day_bars("2026-12-22")    # Tuesday = expiry day
    result = backtest_nifty_spread(tuesday, cfg)
    assert result["summary"]["trades"] == 0
    assert result["summary"]["skipped"].get("expiry_day") == 1


def test_monday_before_expiry_at_most_one_trade_inside_cap():
    cfg = load_expiry_week_config()
    monday = _day_bars("2026-12-21")     # 1 day before Tuesday expiry
    result = backtest_nifty_spread(monday, cfg)
    assert result["summary"]["trades"] <= 1
    if result["summary"]["trades"]:
        assert result["summary"]["worst_day"] >= -330


def test_record_is_idempotent_per_date(tmp_path):
    cfg = load_expiry_week_config()
    record = tmp_path / "expiry_week_paper_record.csv"
    monday = _day_bars("2026-12-21")
    first = record_expiry_week_day(monday, cfg, record)
    second = record_expiry_week_day(monday, cfg, record)
    assert first["date"] == second["date"] == "2026-12-21"
    assert first["net_pnl"] == second["net_pnl"]
    with record.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 1                # no double-count on re-run
    assert rows[0]["strategy"] == "nifty_expiry_week_paper"
    assert "paper only" in rows[0]["source"]


def test_record_rejects_empty_bars(tmp_path):
    with pytest.raises(ValueError):
        record_expiry_week_day(pd.DataFrame(), record_csv=tmp_path / "x.csv")


def test_hf_charges_arithmetic_is_brutal():
    from algobot.expiry_week_paper import hf_charges_arithmetic
    a = hf_charges_arithmetic(100)
    # ~Rs 59/trade x 100 = ~Rs 5,900 charges, cap se ~20 guna.
    assert a["total_charges"] > 5000
    assert a["total_charges"] > 15 * a["daily_loss_cap"]


def test_hf_config_pins():
    from algobot.expiry_week_paper import load_hf_config
    cfg = load_hf_config()
    assert cfg.max_trades_per_day == 100
    assert cfg.max_daily_loss_rupees == 300
    assert cfg.daily_budget_guard is True
    assert cfg.skip_expiry_day is True
    assert cfg.entry_start == "10:15"


def test_hf_day_respects_cap_and_counts_charges():
    from algobot.expiry_week_paper import load_hf_config, simulate_hf_day
    cfg = load_hf_config()
    # Monday before expiry, choppy bars: bohot trades ki koshish hogi,
    # lekin net kabhi Rs 300 cap ke neeche nahi jana chahiye aur
    # charges har trade par ginne chahiye.
    idx = pd.date_range("2026-12-21 09:15", periods=375, freq="1min")
    closes = [25800 + (30 if (i // 10) % 2 else -30) + i * 0.2
              for i in range(len(idx))]
    df = pd.DataFrame({
        "open": closes, "high": [c + 8 for c in closes],
        "low": [c - 8 for c in closes], "close": closes,
        "volume": [0] * len(idx)}, index=idx)
    s = simulate_hf_day(df, cfg)
    assert s["trades"] <= 100
    assert s["net_pnl"] >= -300 - 1  # cap sakht, chhota tolerance
    if s["trades"]:
        assert s["charges"] > 40 * s["trades"]  # charges sach me gine
        assert s["net_pnl"] == pytest.approx(
            s["gross_pnl"] - s["charges"], abs=0.02)


def test_hf_expiry_tuesday_no_trades():
    from algobot.expiry_week_paper import load_hf_config, simulate_hf_day
    s = simulate_hf_day(_day_bars("2026-12-22"), load_hf_config())
    assert s["trades"] == 0
    assert s["stopped_reason"] == "not_expiry_week_day"
