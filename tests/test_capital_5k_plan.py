"""Rs 5,000 plan: maths aur gates ke pins, profit ka koi daava nahi.

Sach jo ye tests band karte hain: Monday ATM lot Rs 5,000 se bada
hai, 1% risk charges se chhota hai, spread charges 2% cap se zyada
hain, aur live gates aaj ki evidence par band hain.
"""
import csv

import pandas as pd
import pytest

from algobot.capital_5k import (
    CAPITAL,
    DAILY_LOSS_CAP,
    charges_comparison,
    live_gates,
    load_5k_config,
    premium_estimate,
    record_5k_day,
    risk_arithmetic,
    spread_estimate,
)
from algobot.nifty_spread import backtest_nifty_spread


def _day_bars(date: str, start: float = 25800.0, step: float = 2.0):
    idx = pd.date_range(f"{date} 09:15", periods=75, freq="5min")
    closes = [start + step * i for i in range(len(idx))]
    return pd.DataFrame({
        "open": [c - step / 2 for c in closes],
        "high": [c + 3 for c in closes],
        "low": [c - 3 for c in closes],
        "close": closes,
        "volume": [0] * len(idx),
    }, index=idx)


def test_config_pins_5k_discipline():
    cfg = load_5k_config()
    assert cfg.capital == CAPITAL == 5000
    assert cfg.lot_size == 65
    assert cfg.max_trades_per_day == 1
    assert cfg.max_daily_loss_rupees == DAILY_LOSS_CAP == 100
    assert cfg.daily_profit_lock_rupees == 100
    assert cfg.max_weekly_loss_rupees == 300
    assert cfg.max_debit_points == 69
    assert cfg.skip_expiry_day is True
    assert cfg.signal_mode == "expiry_week"
    # Current statutory STT, purana 0.1% nahi.
    assert cfg.costs["stt_sell_pct"] == 0.15


def test_monday_atm_lot_bigger_than_5000():
    # Monday entry, ~1.23 din expiry tak, IV 14%: lot ~Rs 5,896.
    est = premium_estimate(25808.10, days_to_expiry=1.23, iv_pct=14)
    assert est["lot_cost"] > CAPITAL
    assert est["fits_5000_with_buffer"] is False
    assert "not a market quote" in est["source"]


def test_spread_debit_fits_but_charges_break_risk_cap():
    spr = spread_estimate(25808.10, days_to_expiry=1.23, iv_pct=14, width=50)
    assert spr["lot_debit"] < CAPITAL
    assert spr["max_profit_gross"] > 0
    risk = risk_arithmetic()
    # 1% risk naked charges se bhi chhota hai.
    assert risk["risk_1pct"] < risk["naked_charges_normal"]
    # Spread charges 2% daily cap se zyada: gross stop negative.
    assert risk["gross_stop_left_at_2pct_spread"] < 0
    # 100 trades/day ke charges poore capital se zyada.
    assert risk["hf_100_trades_charges"] > CAPITAL


def test_kotak_charges_cheaper_than_normal_but_not_zero():
    comp = charges_comparison(100.0)
    assert comp["kotak_rs10"]["naked_round_trip"] \
        < comp["normal_rs20"]["naked_round_trip"]
    assert comp["kotak_first30_rs0"]["naked_round_trip"] \
        < comp["kotak_rs10"]["naked_round_trip"]
    # Brokerage zero ho tab bhi STT/GST/exchange bachte hain.
    assert comp["kotak_first30_rs0"]["naked_round_trip"] > 0


def test_live_gates_closed_on_todays_evidence():
    result = live_gates()
    assert result["live_allowed"] is False
    assert "30plus_paper_trades" in result["unmet"]
    assert "owner_explicit_yes" in result["unmet"]
    full = live_gates({
        "paper_trades": 30,
        "expectancy_after_charges": 10.0,
        "worst_day": -100.0,
        "holdout_passed": True,
        "real_premium_recording": True,
        "capital_fit": True,
        "broker_ready": True,
        "owner_explicit_yes": True,
    })
    assert full["live_allowed"] is True
    assert full["unmet"] == []


def test_expiry_tuesday_never_trades_at_5k():
    cfg = load_5k_config()
    result = backtest_nifty_spread(_day_bars("2026-12-22"), cfg)
    assert result["summary"]["trades"] == 0
    assert result["summary"]["skipped"].get("expiry_day") == 1


def test_record_is_idempotent_and_inside_cap(tmp_path):
    record = tmp_path / "expiry_week_5k_paper_record.csv"
    monday = _day_bars("2026-12-21")
    first = record_5k_day(monday, record_csv=record)
    second = record_5k_day(monday, record_csv=record)
    assert first["date"] == second["date"] == "2026-12-21"
    assert first["net_pnl"] == second["net_pnl"]
    assert first["net_pnl"] >= -DAILY_LOSS_CAP - 1
    assert first["capital"] == 5000
    with record.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 1
    assert rows[0]["strategy"] == "nifty_expiry_week_5k_paper"
    assert "paper only" in rows[0]["source"]


def test_record_rejects_empty_bars(tmp_path):
    with pytest.raises(ValueError):
        record_5k_day(pd.DataFrame(), record_csv=tmp_path / "x.csv")
