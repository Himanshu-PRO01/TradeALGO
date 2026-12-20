"""Look-ahead guard: first-hour signals wait for the first hour.

Bug (found 2026-12-20 evening, before the first expiry-week paper
record): strong_day / expiry_week read the first-hour move from bars
09:15..10:10 (close = 10:15 price), but the three expiry configs
started entries at 09:45. A 09:45 signal therefore decided on
prices up to 10:15 that did not exist yet, and candidate #142's
+Rs 915 walk-forward figure was measured that way.

Fix pinned here:
  * code guard -- no first-hour (or opening-range) signal before
    the window it reads has closed, whatever entry_start says;
  * configs -- all three expiry configs start entries 10:15;
  * HF simulator -- same guard, first entry never before 10:15;
  * re-measurement -- candidate #142 re-run walk-forward with
    entry_start 10:15 on the stored real bars; the honest number
    replaces +Rs 915 in docs. Still 4-ish trades, still luck-sized,
    still paper only. No profit is guaranteed by anything here.
"""
import datetime as dt

import pandas as pd
import pytest

from algobot.capital_5k import load_5k_config
from algobot.data_store import load_bars
from algobot.expiry_week_paper import (
    load_expiry_week_config,
    load_hf_config,
    simulate_hf_day,
)
from algobot.nifty_spread import SpreadConfig, backtest_nifty_spread
from algobot.training import evaluate_walk_forward, walk_forward_windows

FIRST_HOUR_END = dt.time(10, 15)


def _session(date: str, closes: list[float]) -> pd.DataFrame:
    idx = pd.date_range(f"{date} 09:15", periods=len(closes), freq="5min")
    return pd.DataFrame({
        "open": [c - 1 for c in closes],
        "high": [c + 3 for c in closes],
        "low": [c - 3 for c in closes],
        "close": closes,
        "volume": [0] * len(closes),
    }, index=idx)


def _warmup_plus_monday() -> pd.DataFrame:
    """EMA50 needs 50 bars; give it three prior sessions.

    Monday 2026-12-21 (1 day before Tuesday expiry) is flat-ish
    until 10:00, then jumps -- so the first-hour move only exists
    because of bars a 09:45 decision could not have seen.
    """
    frames = []
    for date in ("2026-12-16", "2026-12-17", "2026-12-18"):
        frames.append(_session(date, [25700 + i for i in range(75)]))
    monday = []
    for i in range(75):
        if i < 10:
            monday.append(25800 + i)          # gentle rise, close > VWAP
        elif i == 10:
            monday.append(25900)              # 10:05 bar: the jump
        else:
            monday.append(25910 + 2 * (i - 11))
    frames.append(_session("2026-12-21", monday))
    return pd.concat(frames)


def _cfg(mode: str, entry_start: str = "09:45") -> SpreadConfig:
    # Deliberately the OLD early entry_start: the code guard, not
    # the config, must be what stops the look-ahead.
    return SpreadConfig(
        signal_mode=mode, entry_start=entry_start, entry_end="11:30",
        per_trade_stop_rupees=200, per_trade_target_rupees=450,
        daily_profit_lock_rupees=250, strong_day_min_move_pct=0.05,
        orb_min_width=0, orb_max_width=1000,
    )


def test_expiry_week_no_entry_before_first_hour_completes():
    result = backtest_nifty_spread(_warmup_plus_monday(), _cfg("expiry_week"))
    trades = result["trades"]
    assert len(trades) == 1
    entry = trades.iloc[0]["entry_time"]
    assert entry.date() == dt.date(2026, 12, 21)
    assert entry.time() >= FIRST_HOUR_END, (
        f"entry {entry} decided before first hour completed")


def test_strong_day_no_entry_before_first_hour_completes():
    result = backtest_nifty_spread(_warmup_plus_monday(), _cfg("strong_day"))
    trades = result["trades"]
    assert len(trades) == 1
    assert trades.iloc[0]["entry_time"].time() >= FIRST_HOUR_END


def test_all_expiry_configs_start_at_1015():
    assert load_expiry_week_config().entry_start == "10:15"
    assert load_hf_config().entry_start == "10:15"
    assert load_5k_config().entry_start == "10:15"


def test_hf_first_entry_not_before_1015():
    idx = pd.date_range("2026-12-21 09:15", periods=375, freq="1min")
    closes = [25800 + 0.5 * i for i in range(len(idx))]
    df = pd.DataFrame({
        "open": closes, "high": [c + 2 for c in closes],
        "low": [c - 2 for c in closes], "close": closes,
        "volume": [0] * len(idx)}, index=idx)
    s = simulate_hf_day(df, load_hf_config())
    assert s["trades"] >= 1
    first = pd.Timestamp(s["first_entry_time"])
    assert first.time() >= FIRST_HOUR_END, (
        f"HF first entry {first} before first hour completed")
    assert s["net_pnl"] >= -301  # Rs 300 cap still sakht


def _candidate_142(entry_start: str) -> SpreadConfig:
    """Candidate #142 exactly as logged, only entry_start varies.

    audit_logs/training_experiments_2026-12-20.csv row 142:
    expiry_week, naked, min_move 0.05, entry 09:45-11:30,
    stop Rs 200, target Rs 450, ema_sep 0, orb 15, width 50,
    square_off 15:10; everything else SpreadConfig defaults
    (capital Rs 10,000 paper, lot 65, IV 14% model, lock Rs 200).
    """
    return SpreadConfig(
        signal_mode="expiry_week", naked=True,
        strong_day_min_move_pct=0.05,
        entry_start=entry_start, entry_end="11:30",
        per_trade_stop_rupees=200, per_trade_target_rupees=450,
        min_ema_separation=0.0, orb_minutes=15, spread_width=50,
        square_off="15:10",
    )


def _remeasure(entry_start: str) -> dict:
    df = load_bars("audit_logs/nifty_5m_history.csv")
    days = sorted(set(df.index.date))
    windows = walk_forward_windows(days)["windows"]
    return evaluate_walk_forward(df, _candidate_142(entry_start), windows)


def test_candidate_142_remeasured_without_lookahead():
    """Honest replacement for the +Rs 915 figure.

    Same candidate, same stored real bars, same walk-forward
    windows -- only entry_start corrected 09:45 -> 10:15 (plus
    the code guard). Whatever this prints is the number docs
    must quote, with its tiny trade count attached.
    """
    agg = _remeasure("10:15")
    # Sach kadwa hai: +Rs 915 pura look-ahead tha. Corrected entry
    # par wahi 4 din, chaaro stop, net -Rs 1,024. Ye family ab
    # paper par sirf isliye hai taaki forward record bhi yehi sach
    # dikhaye ya use galat sabit kare -- edge ka koi saboot nahi.
    assert agg["trades"] == 4
    assert agg["net_pnl"] == pytest.approx(-1024.28, abs=0.5)
    assert agg["win_rate_pct"] == 0.0
    assert agg["worst_day"] == pytest.approx(-257.77, abs=0.5)
    assert agg["total_charges"] == pytest.approx(224.27, abs=0.5)
