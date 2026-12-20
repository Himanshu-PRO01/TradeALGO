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

Look-ahead correction (2026-12-20 evening): candidate #142 was
measured with entry_start 09:45 while its first-hour signal reads
prices up to the 10:15 close, so those 4 trades were decided partly
on future prices. Entry now starts 10:15 and the signal code refuses
to decide before the first hour completes (nifty_spread guard).
Re-measured under the corrected rules (same candidate, same stored
bars, same walk-forward windows): net -Rs 1,024 on the same 4
trades, 0% win, worst day -Rs 258, charges Rs 224. The +Rs 915 was
entirely the look-ahead. This family has NO proven edge; it stays
paper-only so the forward record can confirm or kill it honestly.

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
import datetime as dt
from pathlib import Path

import pandas as pd

from .costs import CostModel
from .nifty_spread import SpreadConfig, load_spread_config, next_tuesday, paper_run
from .options import bs_price

CONFIG_PATH = "configs/nifty_expiry_week_paper.yaml"
RECORD_CSV = Path("audit_logs") / "expiry_week_paper_record.csv"
STRATEGY_NAME = "nifty_expiry_week_paper"

# Walk-forward result, look-ahead corrected (entry 10:15). Kept in
# code so the UI/docs quote the honest number, not the old one.
# Pre-correction figure was +Rs 915.04 / 4 trades / 75% win,
# measured at entry 09:45 reading the 10:15 close -- history only,
# never quote it as evidence. Pinned in tests/test_lookahead_guard.py.
BACKTEST_WALK_FORWARD = {
    "net_pnl": -1024.28,
    "trades": 4,
    "win_rate_pct": 0.0,
    "worst_day": -257.77,
    "best_day": 0.0,
    "total_charges": 224.27,
    "test_days": 35,
    "verdict": "negative after look-ahead correction; not evidence; paper only",
    "look_ahead_corrected": True,
    "pre_correction_net_pnl": 915.04,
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
    if dt.time.fromisoformat(cfg.entry_start) < dt.time(10, 15):
        raise ValueError(
            "entry_start 10:15 se pehle nahi: first-hour signal "
            "10:15 close tak ke price padhta hai (look-ahead)")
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


# ---------------------------------------------------------------------------
# High-frequency PAPER mode (owner update 20 Dec 2026: up to 100 trades/day)
#
# Sach pehle: charges hi is mode ko doobate hain. Ek naked ATM trade par
# ~Rs 59 charges hain (candidate #142: Rs 235 / 4 trades), to 100 trades
# matlab ~Rs 5,900 charges ek din me -- Rs 300 daily cap se 20 guna zyada.
# Cap sakht hai, isliye asal me din pehle hi ruk jayega: har trade se pehle
# check hota hai ki stop + charges bache hue loss budget me fit ho, aur
# stop budget ke hisaab se sikudta hai. 100 trades tabhi pure honge jab
# lagbhag har trade jeete -- jo koi strategy guarantee nahi kar sakti.
# Ye mode paper par yehi sach naapne ke liye hai. Real paisa bilkul nahi.
HF_CONFIG_PATH = "configs/nifty_expiry_week_hf_paper.yaml"
HF_RECORD_CSV = Path("audit_logs") / "expiry_week_hf_paper_record.csv"
HF_STRATEGY_NAME = "nifty_expiry_week_hf_paper"
HF_MAX_TRADES_PER_DAY = 100
HF_BASE_STOP_RUPEES = 65.0      # 1 premium point x lot 65
HF_TARGET_RUPEES = 130.0        # 2 premium points gross
HF_MIN_STOP_RUPEES = 26.0       # isse chhota stop = sirf noise, din band
CHARGES_PER_TRADE_ESTIMATE = 58.74  # candidate #142: Rs 234.96 / 4 trades
# First hour = 09:15-10:15. Signal isse pehle decide hua to wo
# 10:15 close wala future price padh lega -- look-ahead, mana hai.
FIRST_HOUR_END = dt.time(10, 15)


def hf_charges_arithmetic(trades: int = HF_MAX_TRADES_PER_DAY) -> dict:
    """Charges ka seedha hisaab, bina koi ummeed jode."""
    total = round(trades * CHARGES_PER_TRADE_ESTIMATE, 2)
    return {
        "trades": trades,
        "charges_per_trade": CHARGES_PER_TRADE_ESTIMATE,
        "total_charges": total,
        "daily_loss_cap": 300.0,
        "gross_needed_to_net_zero": total,
        "gross_needed_per_trade": round(total / max(trades, 1), 2),
    }


def load_hf_config(path: str = HF_CONFIG_PATH) -> SpreadConfig:
    cfg = load_spread_config(path)
    if cfg.signal_mode != "expiry_week" or not cfg.skip_expiry_day:
        raise ValueError("HF paper mode bhi expiry-week hi hai, expiry day never")
    if cfg.max_trades_per_day > HF_MAX_TRADES_PER_DAY:
        raise ValueError("HF paper mode max 100 trades/day")
    if cfg.max_daily_loss_rupees > 300:
        raise ValueError("daily loss cap Rs 300 se upar nahi")
    if dt.time.fromisoformat(cfg.entry_start) < FIRST_HOUR_END:
        raise ValueError(
            "entry_start 10:15 se pehle nahi: first-hour signal "
            "10:15 close tak ke price padhta hai (look-ahead)")
    return cfg


def simulate_hf_day(day_df: pd.DataFrame,
                    cfg: SpreadConfig | None = None) -> dict:
    """Ek din ka HF paper simulation: up to 100 trades, cap Rs 300 hard.

    Signal wahi expiry-week: pehle ghante ka move + VWAP side, sirf
    expiry se 1-2 din pehle, expiry day kabhi nahi. Pehla ghanta
    10:15 par pura hota hai, isliye signal 10:15 se pehle decide
    nahi hota (look-ahead guard; config entry_start usse pehle ho
    tab bhi nahi). Entry agle bar ke open par. Har trade par asal
    charges gine jate hain aur summary me alag dikhte hain. Din
    rukta hai jab: 100 trades pure, +Rs 250 profit lock, ya loss
    budget khatm (cap).
    """
    cfg = cfg or load_hf_config()
    costs = CostModel(**cfg.costs)
    summary = {"trades": 0, "wins": 0, "gross_pnl": 0.0, "charges": 0.0,
               "net_pnl": 0.0, "cap_hit": False, "stopped_reason": "no_signal",
               "max_trades": cfg.max_trades_per_day, "first_entry_time": None}
    if day_df is None or day_df.empty:
        return summary
    date = day_df.index[0].date()
    if date.weekday() == 1 or (next_tuesday(date) - date).days not in (1, 2):
        summary["stopped_reason"] = "not_expiry_week_day"
        return summary

    bars = day_df.copy()
    typical = (bars["high"] + bars["low"] + bars["close"]) / 3.0
    if float(bars["volume"].sum()) > 0:
        bars["vwap"] = (typical * bars["volume"]).cumsum() / bars["volume"].cumsum()
    else:
        bars["vwap"] = typical.expanding().mean()
    # Bars stamped before 10:15 only: on 1-minute bars that is
    # 09:15..10:14 (last close = 10:15 price), on 5-minute bars
    # 09:15..10:10. Including the 10:15-stamped bar would read a
    # close that happens after 10:15.
    first_hour = bars[bars.index.time < FIRST_HOUR_END]
    if first_hour.empty:
        return summary
    fh_move = float(first_hour["close"].iloc[-1]) / float(first_hour["open"].iloc[0]) - 1.0
    need = cfg.strong_day_min_move_pct / 100.0
    if abs(fh_move) < need:
        return summary
    kind = "CE" if fh_move > 0 else "PE"
    entry_start = max(dt.time.fromisoformat(cfg.entry_start), FIRST_HOUR_END)
    entry_end = dt.time.fromisoformat(cfg.entry_end)

    day_net = 0.0
    position = None
    pending = False
    for i in range(len(bars)):
        ts = bars.index[i]
        row = bars.iloc[i]
        t = ts.time()

        if pending and position is None:
            pending = False
            spot = float(row["open"])
            strike = round(spot / 50.0) * 50.0
            expiry = pd.Timestamp(next_tuesday(date)) + pd.Timedelta(hours=15, minutes=30)
            days = max((expiry - ts).total_seconds() / 86400.0, 0.01)
            prem = bs_price(spot, strike, days, cfg.assumed_iv_pct / 100.0, kind)
            debit = prem + cfg.bid_ask_haircut_points
            est_charges = (costs.order_charges("BUY", max(prem, 0.05), cfg.lot_size)
                           + costs.order_charges("SELL", max(prem, 0.05), cfg.lot_size))
            remaining_budget = cfg.max_daily_loss_rupees + day_net
            stop_rupees = min(HF_BASE_STOP_RUPEES, remaining_budget - est_charges)
            if debit * cfg.lot_size + est_charges > cfg.capital:
                summary["stopped_reason"] = "debit_over_paper_capital"
                break
            if stop_rupees < HF_MIN_STOP_RUPEES:
                summary["cap_hit"] = True
                summary["stopped_reason"] = "loss_budget_exhausted"
                break
            position = {"strike": strike, "debit": debit, "prem": prem,
                        "stop_points": stop_rupees / cfg.lot_size,
                        "target_points": HF_TARGET_RUPEES / cfg.lot_size,
                        "entry_index": i}
            if summary["first_entry_time"] is None:
                summary["first_entry_time"] = str(ts)

        if position is not None and i > position["entry_index"]:
            expiry = pd.Timestamp(next_tuesday(date)) + pd.Timedelta(hours=15, minutes=30)
            days = max((expiry - ts).total_seconds() / 86400.0, 0.01)
            iv = cfg.assumed_iv_pct / 100.0
            exit_prem = bs_price(float(row["close"]), position["strike"], days, iv, kind)
            value = exit_prem - cfg.bid_ask_haircut_points
            worst_spot = float(row["low"]) if kind == "CE" else float(row["high"])
            best_spot = float(row["high"]) if kind == "CE" else float(row["low"])
            worst = bs_price(worst_spot, position["strike"], days, iv, kind) - cfg.bid_ask_haircut_points
            best = bs_price(best_spot, position["strike"], days, iv, kind) - cfg.bid_ask_haircut_points
            reason = None
            if worst - position["debit"] <= -position["stop_points"]:
                reason, value = "stop", position["debit"] - position["stop_points"]
            elif best - position["debit"] >= position["target_points"]:
                reason, value = "target", position["debit"] + position["target_points"]
            elif t >= dt.time(15, 10):
                reason = "square_off"
            if reason:
                charges = (costs.order_charges("BUY", max(position["prem"], 0.05), cfg.lot_size)
                           + costs.order_charges("SELL", max(exit_prem, 0.05), cfg.lot_size))
                gross = (value - position["debit"]) * cfg.lot_size
                net = gross - charges
                summary["trades"] += 1
                summary["wins"] += int(net > 0)
                summary["gross_pnl"] += gross
                summary["charges"] += charges
                day_net += net
                position = None
                if day_net <= -cfg.max_daily_loss_rupees:
                    summary["cap_hit"] = True
                    summary["stopped_reason"] = "daily_loss_cap"
                    break
                if day_net >= cfg.daily_profit_lock_rupees:
                    summary["stopped_reason"] = "profit_lock"
                    break
                if summary["trades"] >= cfg.max_trades_per_day:
                    summary["stopped_reason"] = "max_trades"
                    break

        if (position is None and not pending
                and summary["trades"] < cfg.max_trades_per_day
                and entry_start <= t <= entry_end):
            close = float(row["close"])
            if (kind == "CE" and close > float(row["vwap"])) or \
               (kind == "PE" and close < float(row["vwap"])):
                pending = True

    summary["gross_pnl"] = round(summary["gross_pnl"], 2)
    summary["charges"] = round(summary["charges"], 2)
    summary["net_pnl"] = round(day_net, 2)
    if summary["trades"] and summary["stopped_reason"] == "no_signal":
        summary["stopped_reason"] = "day_end"
    return summary


def record_hf_day(df: pd.DataFrame, cfg: SpreadConfig | None = None,
                  record_csv: Path | str = HF_RECORD_CSV) -> dict:
    """HF paper ka ek din record karo: trades, gross, charges, net alag-alag."""
    cfg = cfg or load_hf_config()
    if df is None or df.empty:
        raise ValueError("no bars to paper-run")
    last_day = df.index.normalize().max()
    day_df = df[df.index.normalize() == last_day]
    s = simulate_hf_day(day_df, cfg)
    date_str = str(last_day.date())
    out = Path(record_csv)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    if out.exists():
        with out.open(newline="", encoding="utf-8") as fh:
            rows = [r for r in csv.DictReader(fh) if r.get("date") != date_str]
    row = {
        "date": date_str,
        "strategy": HF_STRATEGY_NAME,
        "trades": s["trades"],
        "max_trades": s["max_trades"],
        "wins": s["wins"],
        "gross_pnl": s["gross_pnl"],
        "charges": s["charges"],
        "net_pnl": s["net_pnl"],
        "cumulative_net_pnl": 0.0,
        "daily_loss_cap": cfg.max_daily_loss_rupees,
        "cap_hit": s["cap_hit"],
        "stopped_reason": s["stopped_reason"],
        "source": "Yahoo ^NSEI delayed, BS-model option prices, paper only",
    }
    rows.append(row)
    rows.sort(key=lambda r: r["date"])
    running = 0.0
    for r in rows:
        running += float(r.get("net_pnl") or 0)
        r["cumulative_net_pnl"] = round(running, 2)
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerows(rows)
    return row
