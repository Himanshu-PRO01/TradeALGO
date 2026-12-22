#!/usr/bin/env python3
"""TradeALGO paper strategy lab — real NIFTY 5m data, Rs 1,000 capital reality check.

PAPER ONLY. No broker, no live orders, no profit promise.

Honesty rules baked in:
- Signals use only bars up to the signal bar close; entry is the NEXT bar open.
- If stop and target are both touched in one bar, the stop is assumed first.
- Every trade pays slippage + an estimated round-trip charge.
- Rs 1,000 cannot buy one NIFTY option lot (lot 65; ATM premium alone is
  several thousand rupees), so trades are simulated as 1 index unit to judge
  signal quality in points, while the capital-fit gate stays FAIL. A strategy
  is only "promotable" with >=30 out-of-sample trades, positive net expectancy
  after charges, and worst day inside the Rs 30 daily-loss cap at Rs 1,000.
- Daily mode appends each day's real bars and re-runs everything. Rules are
  NEVER auto-tuned on one day (that is overfitting); a challenger is promoted
  only on the out-of-sample gates above.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import statistics
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone, timedelta

CAPITAL = 1000.0
RISK_PER_TRADE = 10.0          # 1% of capital
DAILY_MAX_LOSS = 30.0          # 3% hard stop
CHARGE_ROUNDTRIP = 59.0        # est. brokerage+STT+exchange+GST, 1 option round trip
SLIPPAGE_POINTS = 2.0          # round trip, index points
LOT_SIZE = 65
IST = timezone(timedelta(hours=5, minutes=30))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAB_DIR = os.path.join(ROOT, "audit_logs", "strategy_lab")
BARS_CSV = os.path.join(LAB_DIR, "nifty_5m_lab.csv")
SEED_CSV = os.path.join(ROOT, "audit_logs", "nifty_5m_history.csv")
RESULTS_JSON = os.path.join(LAB_DIR, "results.json")
SITE_JSON = os.path.join(ROOT, "cloudflare-site", "site", "assets",
                         "strategy-lab-results.json")
DAILY_LOG = os.path.join(LAB_DIR, "daily_log.jsonl")


# ---------------------------------------------------------------- data
def fetch_yahoo(range_="60d"):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/%5ENSEI"
           f"?interval=5m&range={range_}")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    res = data["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    bars = []
    for i, ts in enumerate(res["timestamp"]):
        o, h, l, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
        if None in (o, h, l, c):
            continue
        dt = datetime.fromtimestamp(ts, IST).replace(tzinfo=None)
        if dt.hour * 60 + dt.minute < 9 * 60 + 15 or dt.hour * 60 + dt.minute > 15 * 60 + 25:
            continue
        bars.append({"dt": dt, "open": o, "high": h, "low": l, "close": c})
    return bars


def load_csv(path):
    bars = []
    if not os.path.exists(path):
        return bars
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            try:
                dt = datetime.fromisoformat(row["datetime"])
                bars.append({"dt": dt, "open": float(row["open"]),
                             "high": float(row["high"]), "low": float(row["low"]),
                             "close": float(row["close"])})
            except (KeyError, ValueError):
                continue
    return bars


def merge_bars(*groups):
    by_dt = {}
    for g in groups:
        for b in g:
            by_dt[b["dt"]] = b
    return [by_dt[k] for k in sorted(by_dt)]


def save_bars(bars):
    os.makedirs(LAB_DIR, exist_ok=True)
    with open(BARS_CSV, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["datetime", "open", "high", "low", "close", "volume"])
        for b in bars:
            w.writerow([b["dt"].strftime("%Y-%m-%d %H:%M:%S"),
                        b["open"], b["high"], b["low"], b["close"], 0])


# ---------------------------------------------------------------- indicators
def ema_series(values, n):
    k = 2 / (n + 1)
    out, prev = [], None
    for v in values:
        prev = v if prev is None else v * k + prev * (1 - k)
        out.append(prev)
    return out


def rsi_series(closes, n=14):
    out = [50.0] * len(closes)
    gains, losses = [], []
    for i in range(1, len(closes)):
        d = closes[i] - closes[i - 1]
        gains.append(max(d, 0.0)); losses.append(max(-d, 0.0))
        if i >= n:
            g = statistics.mean(gains[-n:]); l = statistics.mean(losses[-n:])
            out[i] = 100.0 if l == 0 else 100 - 100 / (1 + g / l)
    return out


def atr_series(bars, n=14):
    out, trs = [], []
    for i, b in enumerate(bars):
        pc = bars[i - 1]["close"] if i else b["close"]
        trs.append(max(b["high"] - b["low"], abs(b["high"] - pc), abs(b["low"] - pc)))
        out.append(statistics.mean(trs[-n:]))
    return out


# ---------------------------------------------------------------- strategies
# Each returns +1 long / -1 short / 0 at bar i (close known), entry next open.
def sig_orb(day, i, ctx):
    if i < 3 or day[i]["dt"].hour >= 12:
        return 0
    hi = max(b["high"] for b in day[:3]); lo = min(b["low"] for b in day[:3])
    if day[i]["close"] > hi and day[i - 1]["close"] <= hi:
        return 1
    if day[i]["close"] < lo and day[i - 1]["close"] >= lo:
        return -1
    return 0


def sig_vwap_reversion(day, i, ctx):
    if i < 12:
        return 0
    mean_tp = statistics.mean((b["high"] + b["low"] + b["close"]) / 3 for b in day[:i + 1])
    dev = (day[i]["close"] - mean_tp) / mean_tp
    if dev > 0.0035:
        return -1
    if dev < -0.0035:
        return 1
    return 0


def sig_ema_cross(day, i, ctx):
    if i < 21:
        return 0
    e9, e21 = ctx["ema9"], ctx["ema21"]
    if e9[i - 1] <= e21[i - 1] and e9[i] > e21[i]:
        return 1
    if e9[i - 1] >= e21[i - 1] and e9[i] < e21[i]:
        return -1
    return 0


def sig_rsi_reversion(day, i, ctx):
    if i < 15 or day[i]["dt"].hour < 10:
        return 0
    r = ctx["rsi"][i]
    if r < 30:
        return 1
    if r > 70:
        return -1
    return 0


def sig_momentum(day, i, ctx):
    if i < 12:
        return 0
    roc = (day[i]["close"] - day[i - 12]["close"]) / day[i - 12]["close"]
    if roc > 0.003:
        return 1
    if roc < -0.003:
        return -1
    return 0


def sig_range_fade(day, i, ctx):
    if i < 30 or day[i]["dt"].hour < 13:
        return 0
    hi = max(b["high"] for b in day[:i]); lo = min(b["low"] for b in day[:i])
    b = day[i]
    if b["high"] >= hi and b["close"] < b["open"]:   # new high rejected
        return -1
    if b["low"] <= lo and b["close"] > b["open"]:    # new low rejected
        return 1
    return 0


STRATEGIES = {
    "orb_breakout": ("Opening-range breakout", sig_orb),
    "vwap_reversion": ("Session-mean reversion", sig_vwap_reversion),
    "ema_cross": ("EMA 9/21 crossover", sig_ema_cross),
    "rsi_reversion": ("RSI extreme reversion", sig_rsi_reversion),
    "momentum_1h": ("1-hour momentum", sig_momentum),
    "range_fade_pm": ("Afternoon range fade", sig_range_fade),
}


def run_day(day, signal_fn):
    """Max 1 trade/day. Returns trade dict or None."""
    closes = [b["close"] for b in day]
    ctx = {"ema9": ema_series(closes, 9), "ema21": ema_series(closes, 21),
           "rsi": rsi_series(closes), "atr": atr_series(day)}
    for i in range(len(day) - 1):
        side = signal_fn(day, i, ctx)
        if not side:
            continue
        entry_bar = day[i + 1]
        if entry_bar["dt"].hour * 60 + entry_bar["dt"].minute > 15 * 60:
            return None
        entry = entry_bar["open"]
        atr = max(ctx["atr"][i], 5.0)
        stop = entry - side * atr
        target = entry + side * 1.5 * atr
        exit_price, reason = day[-1]["close"], "squareoff"
        for b in day[i + 1:]:
            if b["dt"].hour * 60 + b["dt"].minute >= 15 * 60 + 15:
                exit_price, reason = b["close"], "squareoff"
                break
            hit_stop = b["low"] <= stop if side > 0 else b["high"] >= stop
            hit_tgt = b["high"] >= target if side > 0 else b["low"] <= target
            if hit_stop:                      # stop assumed first if both
                exit_price, reason = stop, "stop"
                break
            if hit_tgt:
                exit_price, reason = target, "target"
                break
        gross_pts = side * (exit_price - entry)
        net_rs = gross_pts - SLIPPAGE_POINTS - CHARGE_ROUNDTRIP  # 1 unit
        return {"date": str(day[0]["dt"].date()), "side": side,
                "entry_time": entry_bar["dt"].strftime("%H:%M"),
                "entry": round(entry, 2), "exit": round(exit_price, 2),
                "reason": reason, "gross_points": round(gross_pts, 2),
                "net_rs_1unit": round(net_rs, 2)}
    return None


def summarise(trades):
    if not trades:
        return {"trades": 0}
    nets = [t["net_rs_1unit"] for t in trades]
    gross = [t["gross_points"] for t in trades]
    wins = [n for n in nets if n > 0]
    equity, peak, max_dd = 0.0, 0.0, 0.0
    for n in nets:
        equity += n; peak = max(peak, equity); max_dd = min(max_dd, equity - peak)
    by_day = defaultdict(float)
    for t in trades:
        by_day[t["date"]] += t["net_rs_1unit"]
    return {
        "trades": len(trades),
        "win_rate_pct": round(100 * len(wins) / len(trades), 1),
        "gross_points_total": round(sum(gross), 1),
        "gross_expectancy_pts": round(statistics.mean(gross), 2),
        "charges_total_rs": round(len(trades) * (CHARGE_ROUNDTRIP + SLIPPAGE_POINTS), 0),
        "net_rs_1unit": round(sum(nets), 1),
        "net_expectancy_rs": round(statistics.mean(nets), 2),
        "worst_day_rs": round(min(by_day.values()), 1),
        "max_drawdown_rs": round(max_dd, 1),
    }


def capital_scenarios(test_trades):
    """Modelled option P&L per capital level. ASSUMPTIONS, not real premium:
    ATM delta 0.5, lot 65, premium ~Rs90 (lot cost ~Rs5,850), defined-risk
    spread debit ~Rs1,500. Real premium recording (Upstox/Kotak) replaces
    this model before any live decision."""
    out = {}
    for capital in (1000, 5000, 10000, 25000, 50000, 100000):
        if capital < 1500:
            fit = "NO TRADE: cannot afford one lot or a defined-risk spread"
            lots = 0
        elif capital < 5850:
            fit = "Spread only (modelled debit ~Rs1,500); naked lot unaffordable"
            lots = 1
        else:
            fit = "1 lot / spread affordable on modelled premium"
            lots = 1
        if lots and test_trades:
            nets = [t["gross_points"] * 0.5 * LOT_SIZE
                    - SLIPPAGE_POINTS * 0.5 * LOT_SIZE - CHARGE_ROUNDTRIP
                    for t in test_trades]
            by_day = defaultdict(float)
            for t, n in zip(test_trades, nets):
                by_day[t["date"]] += n
            out[str(capital)] = {
                "fit": fit, "risk_per_trade_rs": capital * 0.01,
                "daily_max_loss_rs": capital * 0.03,
                "modelled_net_total_rs": round(sum(nets), 0),
                "modelled_expectancy_rs": round(statistics.mean(nets), 0),
                "modelled_worst_day_rs": round(min(by_day.values()), 0),
                "worst_day_inside_cap": min(by_day.values()) >= -capital * 0.03,
            }
        else:
            out[str(capital)] = {"fit": fit, "risk_per_trade_rs": capital * 0.01,
                                 "daily_max_loss_rs": capital * 0.03,
                                 "modelled_net_total_rs": None}
    return out


def evaluate(bars):
    days = defaultdict(list)
    for b in bars:
        days[b["dt"].date()].append(b)
    dates = sorted(d for d in days if len(days[d]) >= 40)
    split = int(len(dates) * 0.6)
    train_dates, test_dates = dates[:split], dates[split:]
    results = {}
    for key, (label, fn) in STRATEGIES.items():
        train = [t for d in train_dates if (t := run_day(days[d], fn))]
        test = [t for d in test_dates if (t := run_day(days[d], fn))]
        ts = summarise(test)
        promotable = bool(ts.get("trades", 0) >= 30
                          and ts.get("net_expectancy_rs", -1) > 0
                          and ts.get("worst_day_rs", -999) >= -DAILY_MAX_LOSS)
        results[key] = {"label": label, "train": summarise(train),
                        "test_out_of_sample": ts,
                        "promotable": promotable,
                        "capital_scenarios_modelled": capital_scenarios(test),
                        "recent_test_trades": test[-5:]}
    ranked = sorted(results.items(),
                    key=lambda kv: kv[1]["test_out_of_sample"].get("gross_expectancy_pts", -999),
                    reverse=True)
    return {
        "generated_at_ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M IST"),
        "mode": "PAPER ONLY - no live orders",
        "capital_rs": CAPITAL, "risk_per_trade_rs": RISK_PER_TRADE,
        "daily_max_loss_rs": DAILY_MAX_LOSS,
        "charge_roundtrip_rs_est": CHARGE_ROUNDTRIP,
        "slippage_points": SLIPPAGE_POINTS,
        "breakeven_points_per_trade": CHARGE_ROUNDTRIP + SLIPPAGE_POINTS,
        "capital_fit": ("FAIL: Rs 1,000 cannot buy one NIFTY option lot "
                        f"(lot {LOT_SIZE}); 1-unit paper simulation only. "
                        "Live options need Rs 10,000+ and proven expectancy."),
        "data": {"source": "Yahoo Finance ^NSEI 5m (delayed) + recorded history",
                 "bars": len(bars), "trading_days": len(dates),
                 "from": str(dates[0]) if dates else None,
                 "to": str(dates[-1]) if dates else None,
                 "train_days": len(train_dates), "test_days": len(test_dates)},
        "strategies": results,
        "ranking_by_oos_gross_expectancy": [k for k, _ in ranked],
        "champion": None,
        "verdict": ("No strategy is promotable unless it passes >=30 OOS trades, "
                    "positive net expectancy after charges, worst day inside "
                    "Rs 30. Daily data is appended and re-tested; rules are "
                    "not auto-tuned on single days."),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--daily", action="store_true",
                    help="fetch today's real bars, append, re-run, log the day")
    ap.add_argument("--no-fetch", action="store_true")
    args = ap.parse_args()

    bars = merge_bars(load_csv(SEED_CSV), load_csv(BARS_CSV))
    fetched = 0
    if not args.no_fetch:
        try:
            fresh = fetch_yahoo("60d" if args.daily else "60d")
            fetched = len(fresh)
            bars = merge_bars(bars, fresh)
        except Exception as e:  # keep recorded real data, say so
            print(f"Yahoo fetch failed ({e}); using recorded bars only")
    if not bars:
        raise SystemExit("No real NIFTY bars available - refusing to invent data")
    save_bars(bars)
    report = evaluate(bars)
    report["fetched_bars_this_run"] = fetched
    os.makedirs(LAB_DIR, exist_ok=True)
    with open(RESULTS_JSON, "w") as f:
        json.dump(report, f, indent=1)
    os.makedirs(os.path.dirname(SITE_JSON), exist_ok=True)
    with open(SITE_JSON, "w") as f:
        json.dump(report, f, indent=1)
    if args.daily:
        entry = {"date": report["data"]["to"],
                 "generated_at_ist": report["generated_at_ist"],
                 "bars": report["data"]["bars"],
                 "oos_gross_expectancy_pts": {
                     k: v["test_out_of_sample"].get("gross_expectancy_pts")
                     for k, v in report["strategies"].items()},
                 "promotable": [k for k, v in report["strategies"].items()
                                if v["promotable"]]}
        seen = set()
        if os.path.exists(DAILY_LOG):
            with open(DAILY_LOG) as f:
                seen = {json.loads(l)["date"] for l in f if l.strip()}
        if entry["date"] not in seen:
            with open(DAILY_LOG, "a") as f:
                f.write(json.dumps(entry) + "\n")
    print(json.dumps({"data": report["data"],
                      "ranking": report["ranking_by_oos_gross_expectancy"],
                      "test": {k: v["test_out_of_sample"]
                               for k, v in report["strategies"].items()}},
                     indent=1))


if __name__ == "__main__":
    main()
