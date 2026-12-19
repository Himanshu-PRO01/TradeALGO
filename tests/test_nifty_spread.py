"""Tests for the NIFTY Rs 10k defined-risk debit-spread backtest.

Paper/backtest only: these tests also pin the risk discipline (one trade a
day, Rs 300 daily hard stop, small-profit lock) so it cannot silently loosen.
"""
import pandas as pd
import pytest

from algobot.data import generate_sample_data
from algobot.nifty_spread import (
    SpreadConfig,
    backtest_nifty_spread,
    load_spread_config,
    next_tuesday,
    spread_value,
)
import datetime as dt


def test_next_tuesday():
    assert next_tuesday(dt.date(2026, 12, 19)) == dt.date(2026, 12, 22)  # Sat -> Tue
    assert next_tuesday(dt.date(2026, 12, 22)) == dt.date(2026, 12, 22)  # Tue itself


def test_spread_value_between_zero_and_width():
    value = spread_value(24500, 24500, 24550, "CE", days=4, iv_pct=14)
    assert 0 < value < 50


def test_config_rejects_stop_that_breaks_daily_limit():
    with pytest.raises(ValueError):
        SpreadConfig(per_trade_stop_rupees=400, max_trades_per_day=1,
                     max_daily_loss_rupees=300).validate()


def test_bundled_config_loads_with_tight_risk():
    cfg = load_spread_config("configs/nifty_10k_defined_risk.yaml")
    assert cfg.capital == 10000
    assert cfg.lot_size == 65
    assert cfg.max_daily_loss_rupees == 300
    assert cfg.max_trades_per_day == 1
    assert cfg.daily_profit_lock_rupees == 200


def test_backtest_respects_daily_loss_and_one_trade():
    df = generate_sample_data(days=40, start_price=24500, vol_per_bar=0.0012, seed=7)
    result = backtest_nifty_spread(df, SpreadConfig())
    trades = result["trades"]
    if not trades.empty:
        per_day = trades.groupby(trades["entry_time"].dt.date).size()
        assert per_day.max() <= 1
        # Worst day stays inside the Rs 300 hard stop (small tolerance for
        # charge estimation differences between entry check and exit).
        assert result["summary"]["worst_day"] >= -330
    assert result["summary"]["trades"] == len(trades)


def test_expiry_tuesday_is_skipped():
    df = generate_sample_data(days=14, start_price=24500, vol_per_bar=0.0012,
                              start_date="2026-12-14", seed=3)
    result = backtest_nifty_spread(df, SpreadConfig())
    trades = result["trades"]
    if not trades.empty:
        assert (trades["entry_time"].dt.weekday != 1).all()


def test_paper_run_journals_fake_money_trades():
    from algobot.nifty_spread import paper_run
    df = generate_sample_data(days=40, start_price=24500, vol_per_bar=0.0012, seed=11)
    result = paper_run(df, SpreadConfig())
    assert result["journal_added"] == result["summary"]["trades"]
    if result["journal_added"]:
        assert result["journal_summary"]["net"] == pytest.approx(
            result["summary"]["net_pnl"], abs=0.01)
        assert result["daily_pnl"]["net_pnl"].min() >= -330


def test_naked_mode_pays_fewer_charges_than_spread():
    from algobot.costs import CostModel
    from algobot.nifty_spread import _trade_charges
    costs = CostModel()
    spread = _trade_charges(costs, SpreadConfig(naked=False), 100, 80, 110, 85)
    naked = _trade_charges(costs, SpreadConfig(naked=True), 100, 80, 110, 85)
    assert naked < spread


def test_bundled_config_is_strong_day_naked():
    cfg = load_spread_config("configs/nifty_10k_defined_risk.yaml")
    assert cfg.signal_mode == "strong_day"
    assert cfg.naked is True
    assert cfg.skip_expiry_day is True
    assert cfg.per_trade_stop_rupees + 70 <= cfg.max_daily_loss_rupees
