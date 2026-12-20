"""Asal training loop, phase 1: goal-shaped score + walk-forward search.

The old sandbox loop (agent_research.py) mutated only stop/target on
synthetic worlds and reused the same holdout for selection every
generation -- that holdout was not a holdout, it was a leak. This
module is the honest replacement for the NIFTY Rs 10,000 goal:

  * Score is the owner's goal in rupees: net expectancy per trading
    day AFTER charges, minus a drawdown penalty. Hard reject if the
    worst day breaks the Rs 300 daily loss cap, if there are fewer
    than 30 trades (too little evidence), or if any day has more
    than 1 trade.
  * Search space is small and bounded (signal mode, naked/spread,
    strong-day threshold, entry window, stop/target in rupees,
    EMA separation) -- 4-6 parameters, never a free-for-all.
  * Validation is anchored walk-forward: expanding train window,
    next test window, step forward. Candidates are ranked ONLY on
    test windows they were not tuned on.
  * The final 20% of days is a sealed holdout. The loop never sees
    it during search; it is opened exactly once, for the winner --
    and only if a candidate actually passes every gate. If nothing
    passes, the holdout stays sealed and we say so. No manufactured
    winner.
  * Every candidate tried is appended to an experiments log, so the
    trial count stays honest (best-of-N luck is real).

Rs 200-300/day on Rs 10,000 is 2-3% a day; no honest system can
promise that. Here it is a profit-stop (lock the day at +Rs 200),
not a target the score chases. The score chases positive expectancy
with the loss cap intact. Paper/backtest only; live stays locked.
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import itertools
import random
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .nifty_spread import SpreadConfig, backtest_nifty_spread


@dataclass
class Goal:
    capital: float = 10000.0
    max_daily_loss: float = 300.0
    daily_profit_lock: float = 200.0
    max_trades_per_day: int = 1
    min_trades: int = 30          # below this, evidence is anecdote
    drawdown_penalty: float = 0.5


def score_metrics(net_pnl: float, trades: int, trading_days: int,
                  worst_day: float | None, max_drawdown: float,
                  max_trades_in_a_day: int, goal: Goal | None = None) -> dict:
    """Goal-shaped score. Returns score + gate verdict with reasons."""
    goal = goal or Goal()
    days = max(int(trading_days), 1)
    expectancy_day = net_pnl / days
    score = expectancy_day - goal.drawdown_penalty * abs(max_drawdown) / days
    reasons = []
    if worst_day is not None and worst_day < -goal.max_daily_loss:
        reasons.append(f"worst day Rs {worst_day:.0f} breaks Rs {goal.max_daily_loss:.0f} cap")
    if trades < goal.min_trades:
        reasons.append(f"only {trades} trades (< {goal.min_trades} minimum evidence)")
    if max_trades_in_a_day > goal.max_trades_per_day:
        reasons.append(f"{max_trades_in_a_day} trades in a day (> {goal.max_trades_per_day})")
    if net_pnl <= 0:
        reasons.append("net expectancy after charges is not positive")
    return {
        "score": round(score, 2),
        "expectancy_per_day": round(expectancy_day, 2),
        "net_pnl": round(net_pnl, 2),
        "trades": int(trades),
        "trading_days": days,
        "worst_day": worst_day,
        "max_drawdown": round(max_drawdown, 2),
        "passed": not reasons,
        "reject_reasons": reasons,
    }


def _aggregate(trades: pd.DataFrame, daily_net: dict, test_days: list) -> dict:
    """Aggregate backtest output restricted to the given test days."""
    test_set = set(test_days)
    day_values = [float(daily_net.get(d, 0.0)) for d in test_days]
    if trades is not None and not trades.empty:
        t = trades[trades["entry_time"].dt.date.isin(test_set)]
    else:
        t = pd.DataFrame()
    equity = pd.Series(day_values).cumsum()
    drawdown = float((equity - equity.cummax()).min()) if len(equity) else 0.0
    per_day_counts = (t.groupby(t["entry_time"].dt.date).size()
                      if not t.empty else pd.Series(dtype=int))
    return {
        "net_pnl": float(sum(day_values)),
        "trades": int(len(t)),
        "worst_day": round(min(day_values), 2) if day_values else None,
        "best_day": round(max(day_values), 2) if day_values else None,
        "max_drawdown": drawdown,
        "max_trades_in_a_day": int(per_day_counts.max()) if len(per_day_counts) else 0,
        "win_rate_pct": (round(100.0 * (t["net_pnl"] > 0).mean(), 1)
                         if not t.empty else None),
        "total_charges": round(float(t["charges"].sum()), 2) if not t.empty else 0.0,
    }


def walk_forward_windows(days: list, holdout_fraction: float = 0.2,
                         train_days: int = 10, test_days: int = 5,
                         step_days: int = 5) -> dict:
    """Anchored (expanding-train) windows + a sealed final holdout.

    The holdout days are returned separately and must never be used
    for candidate selection -- only opened once for a gated winner.
    """
    days = sorted(days)
    n_holdout = max(1, int(round(len(days) * holdout_fraction)))
    dev, holdout = days[:-n_holdout], days[-n_holdout:]
    windows = []
    start = train_days
    while start + test_days <= len(dev):
        windows.append({"train": dev[:start],
                        "test": dev[start:start + test_days]})
        start += step_days
    return {"dev_days": dev, "holdout_days": holdout, "windows": windows}


def evaluate_on_days(df: pd.DataFrame, cfg: SpreadConfig,
                     test_days: list, warmup_days: list | None = None) -> dict:
    """Backtest with warmup bars included, scored only on test_days.

    Warmup (past) bars feed EMA/VWAP so indicators are honest at the
    test boundary; trades outside test_days are discarded.
    """
    keep = set(warmup_days or []) | set(test_days)
    mask = pd.Series(df.index.date, index=df.index).isin(keep)
    result = backtest_nifty_spread(df[mask], cfg)
    return _aggregate(result["trades"], result["daily_net"], list(test_days))


def evaluate_walk_forward(df: pd.DataFrame, cfg: SpreadConfig,
                          windows: list) -> dict:
    """Aggregate test-window results across all walk-forward windows."""
    test_days_all: list = []
    merged_trades = []
    daily_net: dict = {}
    for w in windows:
        keep = set(w["train"]) | set(w["test"])
        mask = pd.Series(df.index.date, index=df.index).isin(keep)
        result = backtest_nifty_spread(df[mask], cfg)
        test_days_all.extend(w["test"])
        for d in w["test"]:
            daily_net[d] = float(result["daily_net"].get(d, 0.0))
        t = result["trades"]
        if t is not None and not t.empty:
            merged_trades.append(t[t["entry_time"].dt.date.isin(set(w["test"]))])
    trades = (pd.concat(merged_trades) if merged_trades else pd.DataFrame())
    agg = _aggregate(trades, daily_net, test_days_all)
    agg["test_days"] = len(test_days_all)
    return agg


# Bounded search space: scanner-style signal families + v2 filters.
# Stop is capped so stop + charges fits the Rs 300 daily cap
# (naked ~Rs 62 charges, spread ~Rs 125).
SEARCH_SPACE = {
    "signal_mode": ["strong_day", "orb_breakout", "trend_pullback",
                    "vwap_reversion", "or_fade", "expiry_week", "iv_proxy"],
    "naked": [True, False],
    "strong_day_min_move_pct": [0.05, 0.08, 0.10, 0.15, 0.20, 0.25, 0.35, 0.45],
    "entry_window": [("09:30", "10:30"), ("09:45", "11:30"),
                     ("10:15", "11:30"), ("10:15", "12:30"),
                     ("10:45", "13:30"), ("11:30", "13:30"),
                     ("09:45", "13:30")],
    "stop_target": [(140, 260), (170, 300), (170, 450), (200, 380),
                    (200, 550), (230, 450), (230, 650), (200, 300)],
    "min_ema_separation": [0.0, 5.0, 10.0, 20.0],
    "orb_minutes": [15, 30, 45],
    "spread_width": [50, 100],
    "square_off": ["14:30", "15:10"],
}


def candidate_configs(n_candidates: int = 120, seed: int = 42) -> list[SpreadConfig]:
    """Champion v2 first, then bounded random candidates (seeded)."""
    champion = SpreadConfig()
    rng = random.Random(seed)
    keys = list(SEARCH_SPACE)
    combos = list(itertools.product(*(SEARCH_SPACE[k] for k in keys)))
    rng.shuffle(combos)
    configs = [champion]
    seen = {repr(dataclasses.asdict(champion))}
    for combo in combos:
        if len(configs) >= n_candidates:
            break
        pick = dict(zip(keys, combo))
        stop, target = pick.pop("stop_target")
        if not pick["naked"] and stop > 170:
            continue  # spread charges ~Rs 125; stop must fit Rs 300 cap
        entry_start, entry_end = pick.pop("entry_window")
        cfg = SpreadConfig(entry_start=entry_start, entry_end=entry_end,
                           per_trade_stop_rupees=float(stop),
                           per_trade_target_rupees=float(target), **pick)
        key = repr(dataclasses.asdict(cfg))
        if key in seen:
            continue
        seen.add(key)
        configs.append(cfg)
    return configs


def _cfg_label(cfg: SpreadConfig) -> dict:
    return {
        "signal_mode": cfg.signal_mode,
        "naked": cfg.naked,
        "strong_day_min_move_pct": cfg.strong_day_min_move_pct,
        "entry_start": cfg.entry_start,
        "entry_end": cfg.entry_end,
        "stop_rupees": cfg.per_trade_stop_rupees,
        "target_rupees": cfg.per_trade_target_rupees,
        "min_ema_separation": cfg.min_ema_separation,
        "orb_minutes": cfg.orb_minutes,
        "spread_width": cfg.spread_width,
        "square_off": cfg.square_off,
    }


def run_training(df: pd.DataFrame, n_candidates: int = 120, seed: int = 42,
                 goal: Goal | None = None,
                 log_path: str | Path | None = "audit_logs/training_experiments.csv") -> dict:
    """Search on walk-forward test windows; open holdout only for a winner."""
    goal = goal or Goal()
    days = sorted(set(df.index.date))
    split = walk_forward_windows(days)
    windows, holdout = split["windows"], split["holdout_days"]
    if not windows:
        raise ValueError(f"Not enough days ({len(days)}) for walk-forward windows")

    rows = []
    for i, cfg in enumerate(candidate_configs(n_candidates, seed)):
        agg = evaluate_walk_forward(df, cfg, windows)
        scored = score_metrics(agg["net_pnl"], agg["trades"], agg["test_days"],
                               agg["worst_day"], agg["max_drawdown"],
                               agg["max_trades_in_a_day"], goal)
        rows.append({"candidate": i, "is_champion": i == 0,
                     **_cfg_label(cfg), **agg, **scored,
                     "reject_reasons": "; ".join(scored["reject_reasons"])})
    table = pd.DataFrame(rows)
    if log_path:
        path = Path(log_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        logged = table.copy()
        logged.insert(0, "run_ts", dt.datetime.now().isoformat(timespec="seconds"))
        logged.insert(1, "data_days", len(days))
        logged.to_csv(path, mode="a", header=not path.exists(), index=False)

    passed = table[table["passed"]].sort_values("score", ascending=False)
    champion_row = table.iloc[0].to_dict()
    # Exploratory "best" must not reward doing nothing: rank by
    # expectancy/day among candidates with a minimum of activity.
    active = table[table["trades"] >= 10]
    pool = active if not active.empty else table
    best_exploratory = pool.sort_values(
        "expectancy_per_day", ascending=False).iloc[0].to_dict()

    winner, holdout_result = None, None
    if not passed.empty:
        winner = passed.iloc[0].to_dict()
        cfg = candidate_configs(n_candidates, seed)[int(winner["candidate"])]
        agg = evaluate_on_days(df, cfg, holdout, warmup_days=split["dev_days"])
        holdout_result = {**agg, **score_metrics(
            agg["net_pnl"], agg["trades"], len(holdout), agg["worst_day"],
            agg["max_drawdown"], agg["max_trades_in_a_day"], goal)}

    return {
        "days_total": len(days),
        "dev_days": len(split["dev_days"]),
        "holdout_days": len(holdout),
        "holdout_range": (str(holdout[0]), str(holdout[-1])),
        "windows": len(windows),
        "test_days_per_candidate": int(table.iloc[0]["test_days"]),
        "candidates_tried": int(len(table)),
        "candidates_passed": int(len(passed)),
        "champion_walk_forward": champion_row,
        "best_exploratory": best_exploratory,
        "winner": winner,
        "holdout_result": holdout_result,  # None = sealed, nothing passed
        "table": table,
    }
