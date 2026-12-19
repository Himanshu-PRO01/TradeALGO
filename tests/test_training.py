"""Tests for phase-1 training loop: goal gates, sealed holdout, data store.

These pin the honesty rules: worst day inside Rs 300, minimum evidence,
one trade a day, and a holdout the search never touches.
"""
import datetime as dt

import pandas as pd

from algobot.data_store import append_bars, load_bars, merge_bars, snapshot_rows
from algobot.training import (Goal, candidate_configs, run_training,
                              score_metrics, walk_forward_windows)


def test_score_rejects_worst_day_over_cap():
    s = score_metrics(net_pnl=5000, trades=40, trading_days=40,
                      worst_day=-301, max_drawdown=-400,
                      max_trades_in_a_day=1)
    assert not s["passed"]
    assert any("cap" in r for r in s["reject_reasons"])


def test_score_rejects_too_few_trades_and_overtrading():
    s = score_metrics(net_pnl=5000, trades=10, trading_days=40,
                      worst_day=-100, max_drawdown=-100,
                      max_trades_in_a_day=3)
    assert not s["passed"]
    assert len(s["reject_reasons"]) == 2


def test_score_passes_clean_positive():
    s = score_metrics(net_pnl=2000, trades=35, trading_days=40,
                      worst_day=-296, max_drawdown=-600,
                      max_trades_in_a_day=1)
    assert s["passed"]
    assert s["expectancy_per_day"] == 50.0
    assert s["score"] == 50.0 - 0.5 * 600 / 40


def test_holdout_is_sealed_and_disjoint_from_windows():
    days = [dt.date(2026, 1, 1) + dt.timedelta(days=i) for i in range(50)]
    split = walk_forward_windows(days)
    holdout = set(split["holdout_days"])
    assert len(holdout) == 10
    for w in split["windows"]:
        assert not holdout & set(w["train"])
        assert not holdout & set(w["test"])
        assert max(w["train"]) < min(w["test"])  # no look-ahead


def test_candidates_bounded_and_champion_first():
    configs = candidate_configs(50, seed=1)
    assert len(configs) == 50
    assert configs[0].signal_mode == "strong_day" and configs[0].naked
    for cfg in configs:
        assert cfg.max_daily_loss_rupees == 300
        assert cfg.max_trades_per_day == 1
        assert cfg.skip_expiry_day is True
        # stop + approx charges must fit the Rs 300 daily cap
        charges = 70 if cfg.naked else 130
        assert cfg.per_trade_stop_rupees + charges <= 310


def _bars(days=45, seed=5):
    from algobot.data import generate_sample_data
    return generate_sample_data(days=days, start_price=25000,
                                vol_per_bar=0.0012, seed=seed)


def test_run_training_logs_every_candidate(tmp_path):
    log = tmp_path / "experiments.csv"
    result = run_training(_bars(), n_candidates=12, seed=3,
                          goal=Goal(min_trades=1), log_path=log)
    assert result["candidates_tried"] == 12
    logged = pd.read_csv(log)
    assert len(logged) == 12
    assert result["holdout_days"] >= 1
    # Holdout opens only for a gated winner.
    if result["winner"] is None:
        assert result["holdout_result"] is None


def test_data_store_merge_dedupes_and_appends(tmp_path):
    df = _bars(days=3)
    path = tmp_path / "bars.csv"
    first = append_bars(df, path)
    again = append_bars(df, path)  # same bars again: nothing new
    assert first["bars_added"] == len(df)
    assert again["bars_added"] == 0
    assert len(load_bars(path)) == len(df)
    merged = merge_bars(df, df.iloc[:10])
    assert len(merged) == len(df)


def test_snapshot_rows_atm_band_only():
    calls = pd.DataFrame({
        "strike": [24700, 24950, 25000, 25050, 25300],
        "lastPrice": [300, 120, 95, 70, 10],
        "bid": [298, 118, 93, 68, 9], "ask": [302, 122, 97, 72, 11],
        "impliedVolatility": [0.14] * 5, "openInterest": [100] * 5,
        "volume": [10] * 5,
    })
    rows = snapshot_rows(calls, pd.DataFrame(), "2026-12-22", spot=25010,
                         strikes_each_side=1)
    assert sorted(rows["strike"]) == [24950, 25000, 25050]
    assert (rows["kind"] == "CE").all()
