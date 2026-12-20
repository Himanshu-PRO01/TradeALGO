"""Expiry-week NIFTY paper strategy: forward evidence collector.

This is candidate #142 from the 20 Dec 2026 training run
(audit_logs/training_experiments_2026-12-20.csv): walk-forward test
windows gave +Rs 915 net after charges on only 4 trades (75% win,
worst day -Rs 257, charges Rs 235). Four trades proves nothing --
the median expiry_week candidate lost Rs 616 and 0 of 1,277 total
candidates passed the evidence gates. The strategy therefore runs
on PAPER only, at the Rs 10,000 scale, inside the daily audit
cycle, so forward trades accumulate honestly. No profit is
guaranteed and live execution stays locked elsewhere in this repo.

Owner discipline encoded in configs/nifty_expiry_week_paper.yaml:
1 trade/day, never on Tuesday expiry day (only 1-2 days before),
Rs 200 gross stop inside a Rs 300 hard daily loss cap, Rs 450 gross
target with the day locking at +Rs 250 net (small-profit stop).
Long option only, so risk is defined by the debit paid.

Real capital is Rs 1,000, which cannot buy an ATM NIFTY lot; this
paper record is evidence-gathering at Rs 10,000 scale, not a live
plan. Promotion needs 30+ paper trades with positive expectancy
after charges, capital >= Rs 10,000, and the owner's explicit yes.
"""
from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

from .nifty_spread import SpreadConfig, load_spread_config, paper_run

CONFIG_PATH = "configs/nifty_expiry_week_paper.yaml"
RECORD_CSV = Path("audit_logs") / "expiry_week_paper_record.csv"
STRATEGY_NAME = "nifty_expiry_week_paper"

# Walk-forward result that earned this family a paper watch. Kept in
# code so the UI/docs can quote it without inventing numbers.
BACKTEST_WALK_FORWARD = {
    "net_pnl": 915.04,
    "trades": 4,
    "win_rate_pct": 75.0,
    "worst_day": -257.23,
    "best_day": 393.46,
    "total_charges": 234.96,
    "test_days": 35,
    "verdict": "luck-sized sample, not evidence; paper only",
}


def load_expiry_week_config(path: str = CONFIG_PATH) -> SpreadConfig:
    """Load and sanity-check the expiry-week paper config."""
    cfg = load_spread_config(path)
    if cfg.signal_mode != "expiry_week":
        raise ValueError("expiry-week config must use signal_mode=expiry_week")
    if not cfg.skip_expiry_day:
        raise ValueError("expiry day must stay a no-trade day")
    if cfg.max_trades_per_day != 1:
        raise ValueError("expiry-week paper strategy is 1 trade/day")
    if cfg.max_daily_loss_rupees > 300:
        raise ValueError("daily loss cap must stay at or below Rs 300")
    return cfg


def record_expiry_week_day(df: pd.DataFrame,
                           cfg: SpreadConfig | None = None,
                           record_csv: Path | str = RECORD_CSV) -> dict:
    """Paper-run the last day in ``df`` and append one record row.

    Idempotent per date: re-running the same day replaces its row
    instead of double-counting. Returns the recorded row. Paper
    only -- prices are delayed spot with Black-Scholes-modelled
    option values, labelled as such in the record.
    """
    cfg = cfg or load_expiry_week_config()
    if df is None or df.empty:
        raise ValueError("no bars to paper-run")
    last_day = df.index.normalize().max()
    day_df = df[df.index.normalize() == last_day]
    summary = paper_run(day_df, cfg)["summary"]
    date_str = str(last_day.date())
    net = float(summary.get("net_pnl", 0.0))

    out = Path(record_csv)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    if out.exists():
        with out.open(newline="", encoding="utf-8") as fh:
            rows = [r for r in csv.DictReader(fh) if r.get("date") != date_str]
    cumulative = sum(float(r.get("net_pnl") or 0) for r in rows) + net
    row = {
        "date": date_str,
        "strategy": STRATEGY_NAME,
        "trades": summary.get("trades", 0),
        "net_pnl": round(net, 2),
        "cumulative_net_pnl": round(cumulative, 2),
        "daily_loss_cap": cfg.max_daily_loss_rupees,
        "source": "Yahoo ^NSEI 5m delayed, BS-model option prices, paper only",
    }
    rows.append(row)
    rows.sort(key=lambda r: r["date"])
    # Cumulative must follow date order even if days arrive late.
    running = 0.0
    for r in rows:
        running += float(r.get("net_pnl") or 0)
        r["cumulative_net_pnl"] = round(running, 2)
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerows(rows)
    return row
