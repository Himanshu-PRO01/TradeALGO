"""NIFTY intraday debit-spread strategy for a small (Rs 10,000) account.

Paper / backtest only. Live execution stays locked elsewhere in this repo
(see execution_policy.py); nothing here places, or can place, a real order.

Why a debit spread instead of buying a naked ATM option?
With a Rs 500 daily loss limit and a 65-unit lot, a naked option stop would
have to sit about 7 premium points from entry -- normal noise hits that.
A 50-point debit spread (buy ATM, sell 50 points further out) has a defined
maximum loss (the debit paid), slower theta bleed (the sold leg offsets part
of it), and a smaller debit, so a rupee stop/target is reachable without
needing a jackpot move. The trade-off is honest too: profit is capped at
the spread width minus the debit, and four order legs pay more charges.

v2 signal (2026-12-19 retest, real Yahoo ^NSEI 5m, 22 Sep-18 Dec 2026):
the original trend-pullback debit spread lost Rs 4,134 over 16 trades
(6.2% win) -- 4-leg charges (~Rs 125/trade) plus a noise-tight stop ate
it. The improved default trades ONLY strong-trend days (first-hour move
>= 0.25% with EMA/VWAP alignment, entry 10:15-11:30), naked ATM buy
(2 legs, ~Rs 62 charges), stop Rs 230 gross / target Rs 450 gross.
Result: 13 trades, 46.2% win, net +Rs 282 -- BUT split-sample is weak
(first half -Rs 199, second half +Rs 481 on only 3 trades) and the
result flips negative if the bid-ask haircut doubles or assumed IV
moves. That is NOT proven edge; it is paper-only until forward paper
trading on real prices says otherwise. Expiry-day (Tuesday 0DTE)
variants were tested separately and every one won 0% -- theta eats the
buyer -- so expiry day stays a no-trade day.

Look-ahead guard (2026-12-20): the first-hour move uses the 09:15-10:15
bars, so strong_day / expiry_week signals may only be decided once that
hour is complete (bar index >= 11, decided at its 10:15 close), whatever
entry_start a config asks for. The expiry configs previously started
entries at 09:45, which decided trades on prices up to 10:15 that did
not exist yet; they now start at 10:15. Opening-range modes get the
same treatment: no signal before the opening range itself is complete.

Small-profit discipline (the account owner's stated preference):
  * per-trade gross target is small (default Rs 450, ~Rs 385 after
    charges), stop is smaller (Rs 230 gross, ~Rs 296 with charges);
  * once the day is up Rs 200, trading stops -- profit is locked, not chased;
  * at most 1 trade a day -- no overtrading, no revenge trade;
  * Rs 300 daily loss is a hard stop, Rs 600 weekly loss stops the week.
  Note the floor: 4 spread legs pay roughly Rs 125 in charges alone, so
  a per-trade net risk of Rs 100-150 is not honestly achievable with a
  spread: charges alone are ~Rs 125, and a Rs 120 gross stop is only
  ~1.9 premium points -- normal 5-minute noise hit it in every backtest
  trade (0% win rate). Rs 170 gross stop + charges ~= Rs 295 worst day
  is the practical floor inside a Rs 300 daily limit.

Pricing honesty: option values in the backtest are Black-Scholes estimates
(algobot.options.bs_price) at a fixed assumed IV, with a bid-ask haircut and
per-leg charges on top. Real fills will differ, especially near expiry and
on event days. Results on the bundled qa/ CSV are on realistic-but-fake data
and say nothing about future profit. There is no profit guarantee.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

import pandas as pd
import yaml

from .costs import CostModel
from .indicators import ema
from .options import bs_price

TUESDAY = 1  # NIFTY weekly expiry weekday (Mon=0)

# 5-minute bars 09:15..10:10; the last one's close is the 10:15 price.
# A first-hour signal decided before bar index 11 closes would use
# prices from the future, so the guard below forbids it outright.
FIRST_HOUR_BARS = 12
FIRST_HOUR_MODES = ("strong_day", "expiry_week")
ORB_MODES = ("orb_breakout", "or_fade")


def _first_hour_move(bars: pd.DataFrame, i: int) -> float | None:
    """First-hour (09:15-10:15) move, or None while it is incomplete.

    ``i`` is the index of the bar whose close decides the signal.
    Until bar 11 (stamped 10:10) has closed, the 10:15 price does
    not exist yet, so there is honestly no first-hour move to read.
    """
    if i < FIRST_HOUR_BARS - 1 or len(bars) < FIRST_HOUR_BARS:
        return None
    first_hour = bars.iloc[:FIRST_HOUR_BARS]
    return float(first_hour["close"].iloc[-1]) / float(first_hour["open"].iloc[0]) - 1.0


@dataclass
class SpreadConfig:
    capital: float = 10000.0
    lot_size: int = 65
    spread_width: int = 50            # strike distance between the two legs
    max_debit_points: float = 200.0    # skip the trade if the spread costs more
    per_trade_stop_rupees: float = 230.0
    # Gross target: charges (~Rs 125 for 4 legs) come out of this, so a
    # Rs 380 gross target is roughly Rs 255 net -- the small daily profit.
    per_trade_target_rupees: float = 450.0
    daily_profit_lock_rupees: float = 200.0
    max_daily_loss_rupees: float = 300.0
    max_weekly_loss_rupees: float = 600.0
    max_trades_per_day: int = 1
    assumed_iv_pct: float = 14.0      # model assumption, NOT a market quote
    bid_ask_haircut_points: float = 1.0   # total, applied on entry and on exit
    entry_start: str = "10:15"
    entry_end: str = "11:30"
    square_off: str = "15:10"
    skip_expiry_day: bool = True
    orb_minutes: int = 15
    orb_min_width: float = 25.0       # narrower = sideways, do not trade
    orb_max_width: float = 140.0      # wider = already moved / too wild
    breakout_buffer_points: float = 5.0
    signal_mode: str = "strong_day"  # or "orb_breakout" / "strong_day"
    naked: bool = True               # True = buy ATM only (2 legs, less charges)
    # HF paper mode: har trade se pehle bacha hua daily loss budget
    # check hota hai aur stop usi hisaab se sikudta hai, isliye
    # stop x trades wala seedha hisaab lagu nahi hota. Cap phir bhi
    # sakht hai -- budget khatm to din band. Sirf paper simulator
    # (expiry_week_paper.simulate_hf_day) isse istemal karta hai.
    daily_budget_guard: bool = False
    strong_day_min_move_pct: float = 0.25  # first-hour move needed (strong_day)
    min_ema_separation: float = 0.0  # |EMA20-EMA50| points needed to enter
    costs: dict = field(default_factory=lambda: {
        # EXAMPLE option charges; check your broker's calculator and edit.
        "brokerage_flat": 20.0,       # per executed order (4 orders per trade)
        "stt_sell_pct": 0.1,          # options STT on sell side, % of premium
        "exchange_txn_pct": 0.035,
        "sebi_fee_pct": 0.0001,
        "stamp_buy_pct": 0.003,
        "gst_pct": 18.0,
        "slippage_bps": 0.0,          # bid-ask haircut above covers friction
    })

    def validate(self) -> "SpreadConfig":
        if self.capital <= 0 or self.lot_size < 1:
            raise ValueError("capital and lot_size must be positive")
        if (not self.daily_budget_guard
                and self.per_trade_stop_rupees * self.max_trades_per_day > self.max_daily_loss_rupees):
            raise ValueError(
                "per-trade stop x max trades must fit inside the daily loss limit"
            )
        if self.daily_profit_lock_rupees <= 0:
            raise ValueError("daily profit lock must be above 0")
        return self


def load_spread_config(path: str) -> SpreadConfig:
    """Load configs/nifty_10k_defined_risk.yaml (its own small schema)."""
    with open(path, "r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    section = (
        raw.get("strategy", {}).get("params", {}).get("nifty_spread")
        or raw.get("nifty_spread")
        or raw
    )
    known = set(SpreadConfig.__dataclass_fields__)
    unknown = set(section) - known
    if unknown:
        raise ValueError(f"Unknown setting(s) in {path}: {', '.join(sorted(unknown))}")
    return SpreadConfig(**section).validate()


def next_tuesday(day: dt.date) -> dt.date:
    """Expiry date for a trade taken on `day` (same day if it is Tuesday)."""
    return day + dt.timedelta(days=(TUESDAY - day.weekday()) % 7)


def _days_to_expiry(ts: pd.Timestamp) -> float:
    expiry = pd.Timestamp(next_tuesday(ts.date())) + pd.Timedelta(hours=15, minutes=30)
    return max((expiry - ts).total_seconds() / 86400.0, 0.01)


def spread_value(spot: float, long_strike: float, short_strike: float,
                 kind: str, days: float, iv_pct: float) -> float:
    """Model value of the debit spread, in premium points."""
    iv = iv_pct / 100.0
    long_value = bs_price(spot, long_strike, days, iv, kind)
    if short_strike == long_strike:  # naked marker
        return long_value
    return long_value - bs_price(spot, short_strike, days, iv, kind)


def _leg_charges(costs: CostModel, side: str, premium: float, qty: int) -> float:
    return costs.order_charges(side, max(premium, 0.05), qty)


def _trade_charges(costs: CostModel, cfg: SpreadConfig, long_prem: float,
                   short_prem: float, exit_long: float, exit_short: float) -> float:
    q = cfg.lot_size
    total = _leg_charges(costs, "BUY", long_prem, q) + _leg_charges(costs, "SELL", exit_long, q)
    if not cfg.naked:
        total += _leg_charges(costs, "SELL", short_prem, q) + _leg_charges(costs, "BUY", exit_short, q)
    return total


def backtest_nifty_spread(df: pd.DataFrame, cfg: SpreadConfig | None = None) -> dict:
    """Run the strategy on 5-minute NIFTY bars. Returns trades + summary.

    Signal at a bar's close, entry at the NEXT bar's open (no look-ahead).
    First-hour and opening-range signals additionally wait until the
    window they read is complete, even if entry_start is earlier.
    Exits are valued at the close of the bar that triggers them, minus the
    bid-ask haircut, so fills are approximations -- treat results as a
    reality check on the rules, not as a promise.
    """
    cfg = (cfg or SpreadConfig()).validate()
    costs = CostModel(**cfg.costs)
    work = df.copy()
    work["ema20"] = ema(work["close"], 20)
    work["ema50"] = ema(work["close"], 50)
    typical = (work["high"] + work["low"] + work["close"]) / 3.0
    day_key = work.index.normalize()
    cum_volume = work["volume"].groupby(day_key).cumsum()
    work["vwap"] = (typical * work["volume"]).groupby(day_key).cumsum() / cum_volume.replace(0.0, float("nan"))
    # Index feeds (e.g. Yahoo ^NSEI) report zero volume: fall back to the
    # cumulative mean of typical price so the VWAP filter still works.
    fallback = typical.groupby(day_key).expanding().mean().reset_index(level=0, drop=True)
    work["vwap"] = work["vwap"].fillna(fallback)

    entry_start = dt.time.fromisoformat(cfg.entry_start)
    entry_end = dt.time.fromisoformat(cfg.entry_end)
    square_off = dt.time.fromisoformat(cfg.square_off)
    stop_points = cfg.per_trade_stop_rupees / cfg.lot_size
    target_points = cfg.per_trade_target_rupees / cfg.lot_size

    trades: list[dict] = []
    skipped: dict[str, int] = {}
    day_net: dict[dt.date, float] = {}
    week_net: dict[tuple[int, int], float] = {}
    daily_cap_hits = 0
    profit_lock_days = 0

    def skip(reason: str) -> None:
        skipped[reason] = skipped.get(reason, 0) + 1

    for day, bars in work.groupby(day_key):
        date = day.date()
        if cfg.skip_expiry_day and date.weekday() == TUESDAY:
            skip("expiry_day")
            continue
        orb_bars = bars.iloc[: cfg.orb_minutes // 5]
        if len(orb_bars) < cfg.orb_minutes // 5:
            skip("short_day")
            continue
        orh, orl = float(orb_bars["high"].max()), float(orb_bars["low"].min())
        if not (cfg.orb_min_width <= orh - orl <= cfg.orb_max_width):
            skip("orb_width_filter")
            continue

        week = (date.isocalendar().year, date.isocalendar().week)
        taken = 0
        position = None
        pending = None  # (direction, kind) decided at previous close
        day_done = False

        for i in range(len(bars)):
            ts = bars.index[i]
            row = bars.iloc[i]
            t = ts.time()

            # Fill yesterday's... no: previous bar's decision at this open.
            if pending is not None and position is None and not day_done:
                direction, kind = pending
                pending = None
                spot = float(row["open"])
                atm = round(spot / 50.0) * 50.0
                long_strike = atm
                short_strike = atm if cfg.naked else (atm + cfg.spread_width if kind == "CE" else atm - cfg.spread_width)
                days = _days_to_expiry(ts)
                iv = cfg.assumed_iv_pct / 100.0
                long_prem = bs_price(spot, long_strike, days, iv, kind)
                short_prem = bs_price(spot, short_strike, days, iv, kind)
                debit = (long_prem if cfg.naked else long_prem - short_prem) + cfg.bid_ask_haircut_points
                est_charges = _trade_charges(costs, cfg, long_prem, short_prem,
                                             long_prem, short_prem)
                if debit > cfg.max_debit_points:
                    skip("debit_too_high")
                elif debit * cfg.lot_size + est_charges > cfg.capital:
                    skip("debit_over_capital")
                elif day_net.get(date, 0.0) - cfg.per_trade_stop_rupees - est_charges < -cfg.max_daily_loss_rupees:
                    skip("daily_loss_budget")
                elif week_net.get(week, 0.0) - cfg.per_trade_stop_rupees - est_charges < -cfg.max_weekly_loss_rupees:
                    skip("weekly_loss_budget")
                else:
                    position = {
                        "entry_time": ts, "direction": direction, "kind": kind,
                        "long_strike": long_strike, "short_strike": short_strike,
                        "debit": debit, "long_prem": long_prem, "short_prem": short_prem,
                        "entry_spot": spot,
                    }
                    taken += 1

            # Manage an open position at this bar's close.
            if position is not None:
                spot = float(row["close"])
                days = _days_to_expiry(ts)
                iv = cfg.assumed_iv_pct / 100.0
                exit_long = bs_price(spot, position["long_strike"], days, iv, position["kind"])
                exit_short = bs_price(spot, position["short_strike"], days, iv, position["kind"])
                value = (exit_long if cfg.naked else exit_long - exit_short) - cfg.bid_ask_haircut_points
                # Intrabar extremes: if the bar's worst spot would have hit
                # the stop, fill AT the stop level (like the main engine);
                # same for target. If both hit in one bar, stop wins.
                worst_spot = float(row["low"]) if position["kind"] == "CE" else float(row["high"])
                best_spot = float(row["high"]) if position["kind"] == "CE" else float(row["low"])
                worst_value = spread_value(worst_spot, position["long_strike"],
                                           position["short_strike"], position["kind"],
                                           days, cfg.assumed_iv_pct) - cfg.bid_ask_haircut_points
                best_value = spread_value(best_spot, position["long_strike"],
                                          position["short_strike"], position["kind"],
                                          days, cfg.assumed_iv_pct) - cfg.bid_ask_haircut_points
                change = value - position["debit"]
                reason = None
                if worst_value - position["debit"] <= -stop_points:
                    reason = "stop"
                    value = position["debit"] - stop_points
                    change = -stop_points
                elif best_value - position["debit"] >= target_points:
                    reason = "target"
                    value = position["debit"] + target_points
                    change = target_points
                elif cfg.signal_mode == "orb_breakout" and position["kind"] == "CE" and spot < orh:
                    reason = "back_inside_range"
                elif cfg.signal_mode == "orb_breakout" and position["kind"] == "PE" and spot > orl:
                    reason = "back_inside_range"
                elif t >= square_off:
                    reason = "square_off"
                if reason:
                    charges = _trade_charges(costs, cfg, position["long_prem"],
                                             position["short_prem"], exit_long, exit_short)
                    gross = change * cfg.lot_size
                    net = gross - charges
                    trades.append({
                        "entry_time": position["entry_time"], "exit_time": ts,
                        "kind": position["kind"],
                        "long_strike": position["long_strike"],
                        "short_strike": position["short_strike"],
                        "debit_points": round(position["debit"], 2),
                        "exit_value_points": round(value, 2),
                        "gross_pnl": round(gross, 2), "charges": round(charges, 2),
                        "net_pnl": round(net, 2), "exit_reason": reason,
                    })
                    day_net[date] = day_net.get(date, 0.0) + net
                    week_net[week] = week_net.get(week, 0.0) + net
                    position = None
                    # Small-profit / hard-loss discipline: day ends here.
                    if day_net[date] >= cfg.daily_profit_lock_rupees:
                        profit_lock_days += 1
                        day_done = True
                    elif net >= cfg.per_trade_target_rupees * 0.8:
                        day_done = True  # small target hit: band karo, no greed
                    elif day_net[date] <= -cfg.max_daily_loss_rupees:
                        daily_cap_hits += 1
                        day_done = True
                    elif week_net[week] <= -cfg.max_weekly_loss_rupees:
                        day_done = True

            # Look for a signal at this close (filled next bar).
            # Guard: a signal may only read a window that has finished.
            # First-hour modes need bar 11 closed (10:15); opening-range
            # modes need the whole opening range closed. An early
            # entry_start in a config cannot override this.
            window_ready = True
            if cfg.signal_mode in FIRST_HOUR_MODES:
                window_ready = i >= FIRST_HOUR_BARS - 1
            elif cfg.signal_mode in ORB_MODES:
                window_ready = i >= cfg.orb_minutes // 5 - 1
            if (position is None and pending is None and not day_done
                    and taken < cfg.max_trades_per_day
                    and window_ready
                    and entry_start <= t <= entry_end
                    and pd.notna(row["ema50"]) and pd.notna(row["vwap"])):
                close = float(row["close"])
                prev = bars.iloc[i - 1] if i else row
                if abs(row["ema20"] - row["ema50"]) < cfg.min_ema_separation:
                    pass
                elif cfg.signal_mode == "strong_day":
                    fh_move = _first_hour_move(bars, i)
                    need = cfg.strong_day_min_move_pct / 100.0
                    if fh_move is not None and fh_move >= need and row["ema20"] > row["ema50"] and close > row["vwap"]:
                        pending = ("LONG", "CE")
                    elif fh_move is not None and fh_move <= -need and row["ema20"] < row["ema50"] and close < row["vwap"]:
                        pending = ("SHORT", "PE")
                elif cfg.signal_mode == "orb_breakout":
                    if (close > orh + cfg.breakout_buffer_points
                            and row["ema20"] > row["ema50"] and close > row["vwap"]):
                        pending = ("LONG", "CE")
                    elif (close < orl - cfg.breakout_buffer_points
                            and row["ema20"] < row["ema50"] and close < row["vwap"]):
                        pending = ("SHORT", "PE")
                elif cfg.signal_mode == "vwap_reversion":
                    # Stretched away from VWAP proxy, first turn back.
                    stretch = cfg.strong_day_min_move_pct / 100.0
                    if close < row["vwap"] * (1 - stretch) and close > float(prev["close"]):
                        pending = ("LONG", "CE")
                    elif close > row["vwap"] * (1 + stretch) and close < float(prev["close"]):
                        pending = ("SHORT", "PE")
                elif cfg.signal_mode == "or_fade":
                    # Failed opening-range breakout: back inside = fade.
                    if float(prev["close"]) > orh and close < orh:
                        pending = ("SHORT", "PE")
                    elif float(prev["close"]) < orl and close > orl:
                        pending = ("LONG", "CE")
                elif cfg.signal_mode == "expiry_week":
                    # Only 1-2 days before Tuesday expiry (never expiry day).
                    dte = (next_tuesday(date) - date).days
                    fh_move = _first_hour_move(bars, i)
                    need = cfg.strong_day_min_move_pct / 100.0
                    if fh_move is not None and dte in (1, 2) and fh_move >= need and close > row["vwap"]:
                        pending = ("LONG", "CE")
                    elif fh_move is not None and dte in (1, 2) and fh_move <= -need and close < row["vwap"]:
                        pending = ("SHORT", "PE")
                elif cfg.signal_mode == "iv_proxy":
                    # Realized-vol proxy: day range so far vs stretch need.
                    day_range_pct = (float(bars["high"].iloc[:i+1].max()) - float(bars["low"].iloc[:i+1].min())) / close * 100.0
                    if day_range_pct >= cfg.strong_day_min_move_pct and row["ema20"] > row["ema50"] and close > row["vwap"]:
                        pending = ("LONG", "CE")
                    elif day_range_pct >= cfg.strong_day_min_move_pct and row["ema20"] < row["ema50"] and close < row["vwap"]:
                        pending = ("SHORT", "PE")
                else:  # trend_pullback: buy the dip inside an uptrend, not the chase
                    if (row["ema20"] > row["ema50"] and close > row["vwap"]
                            and prev["close"] <= prev["ema20"] and close > row["ema20"]):
                        pending = ("LONG", "CE")
                    elif (row["ema20"] < row["ema50"] and close < row["vwap"]
                            and prev["close"] >= prev["ema20"] and close < row["ema20"]):
                        pending = ("SHORT", "PE")

        if day_net.get(date, 0.0) <= -cfg.max_daily_loss_rupees and not day_done:
            daily_cap_hits += 1

    frame = pd.DataFrame(trades)
    summary = summarise(frame, cfg, day_net)
    summary["skipped"] = skipped
    summary["daily_cap_hits"] = daily_cap_hits
    summary["profit_lock_days"] = profit_lock_days
    summary["days_traded"] = len(day_net)
    return {"trades": frame, "summary": summary, "daily_net": day_net}


def summarise(frame: pd.DataFrame, cfg: SpreadConfig, day_net: dict) -> dict:
    if frame.empty:
        return {"trades": 0, "net_pnl": 0.0, "win_rate_pct": None,
                "avg_win": None, "avg_loss": None, "total_charges": 0.0,
                "expectancy_per_trade": None, "max_drawdown": 0.0,
                "worst_day": None, "best_day": None}
    wins = frame.loc[frame["net_pnl"] > 0, "net_pnl"]
    losses = frame.loc[frame["net_pnl"] <= 0, "net_pnl"]
    equity = cfg.capital + frame["net_pnl"].cumsum()
    drawdown = float((equity - equity.cummax()).min())
    return {
        "trades": int(len(frame)),
        "net_pnl": round(float(frame["net_pnl"].sum()), 2),
        "win_rate_pct": round(100.0 * len(wins) / len(frame), 1),
        "avg_win": round(float(wins.mean()), 2) if len(wins) else None,
        "avg_loss": round(float(losses.mean()), 2) if len(losses) else None,
        "total_charges": round(float(frame["charges"].sum()), 2),
        "expectancy_per_trade": round(float(frame["net_pnl"].mean()), 2),
        "max_drawdown": round(drawdown, 2),
        "worst_day": round(min(day_net.values()), 2) if day_net else None,
        "best_day": round(max(day_net.values()), 2) if day_net else None,
    }


def paper_run(df: pd.DataFrame, cfg: SpreadConfig | None = None,
              log_path: str = ":memory:") -> dict:
    """Fake-money run: simulate on (delayed/sample) prices, journal the trades.

    This is the paper-trading path -- no broker, no Groww, no real order.
    Groww has no paper/fake-money mode and its API is for real orders only,
    so simulated trading lives here in TradeALGO's PaperLog journal with the
    same Rs 300 daily loss cap. Returns summary + daily P&L frame.
    """
    from .paper_trading import PaperLog

    result = backtest_nifty_spread(df, cfg)
    log = PaperLog(log_path)
    run_key = "nifty_10k_defined_risk_paper"
    rows = []
    for trade in result["trades"].to_dict("records"):
        rows.append({
            "entry_time": str(trade["entry_time"]),
            "exit_time": str(trade["exit_time"]),
            "side": "LONG" if trade["kind"] == "CE" else "SHORT",
            "qty": (cfg or SpreadConfig()).lot_size,
            "entry_price": trade["debit_points"],
            "exit_price": trade["exit_value_points"],
            "gross_pnl": trade["gross_pnl"],
            "costs": trade["charges"],
            "net_pnl": trade["net_pnl"],
            "exit_reason": trade["exit_reason"],
            "logged_at": str(trade["exit_time"]),
        })
    added = log.add_trades(run_key, "NIFTY", rows) if rows else 0
    return {
        "summary": result["summary"],
        "journal_added": added,
        "journal_summary": log.summary(run_key),
        "daily_pnl": log.daily_pnl(run_key),
    }
