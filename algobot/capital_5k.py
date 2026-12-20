"""Rs 5,000 capital plan: maths, gates, aur expiry-week paper record.

Owner update 20 Dec 2026: capital Rs 5,000 tak ho sakta hai.
Sach pehle (CAPITAL_5000_PLAN.md): Monday ATM NIFTY lot IV 14% par
~Rs 5,896 hai, Rs 5,000 me aam taur par aata hi nahi; 50-point
spread ka debit ~Rs 1,550 fit hai lekin uske round-trip charges
~Rs 119 hain, jo 2% risk budget (Rs 100) se hi zyada hain. 1% risk
(Rs 50) naked charges (~Rs 62 normal broker) se bhi chhota hai.

Isliye ye module teen kaam karta hai:
1. Premium/spread/charges ka seedha hisaab (BS model estimate,
   real premium nahi -- wo broker option chain se hi milega).
2. Live gates ki checklist jo abhi band hai (evidence 4 trades,
   0/1,277 candidates pass; koi profit guarantee nahi).
3. Expiry-week strategy ka Rs 5,000 scale paper record, daily
   audit cycle ke saath, taaki forward saboot jama ho ya idea
   imaandari se band ho. Real paisa bilkul nahi.
"""
from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

from .costs import CostModel
from .nifty_spread import SpreadConfig, load_spread_config, paper_run
from .options import bs_price

CAPITAL = 5000.0
LOT_SIZE = 65
RISK_PCT_PER_TRADE = 2.0                 # 1% = Rs 50 charges se chhota hai
DAILY_LOSS_CAP = CAPITAL * RISK_PCT_PER_TRADE / 100.0   # Rs 100 hard
WEEKLY_LOSS_CAP = 300.0                  # 6%
MONTHLY_REVIEW_STOP = 500.0              # 10% par ruk kar review
PROFIT_LOCK = 100.0                      # +2% net, din band
MAX_DEBIT_POINTS = 69.0                  # 69x65=4,485 + charges + buffer
BUFFER_RUPEES = 400.0

CONFIG_PATH = "configs/nifty_expiry_week_5k_paper.yaml"
RECORD_CSV = Path("audit_logs") / "expiry_week_5k_paper_record.csv"
STRATEGY_NAME = "nifty_expiry_week_5k_paper"

# Current statutory rates (options STT sell 0.15% of premium from
# 1 Apr 2026, NSE transaction 0.03553%). Purane configs me STT 0.1%
# hai, wo purana rate hai. Brokerage hi broker ke hisaab se badalta
# hai: normal ~Rs 20/order, Kotak Neo F&O Rs 10/order, naya Kotak
# account pehle 30 din Rs 0 (20 Dec 2026 ko verify; badal sakta hai,
# account kholne se pehle broker ki charges page dobara dekho).
STATUTORY_COSTS = {
    "stt_sell_pct": 0.15,
    "exchange_txn_pct": 0.03553,
    "sebi_fee_pct": 0.0001,
    "stamp_buy_pct": 0.003,
    "gst_pct": 18.0,
    "slippage_bps": 0.0,
}
BROKERAGE_SCENARIOS = {
    "normal_rs20": 20.0,
    "kotak_rs10": 10.0,
    "kotak_first30_rs0": 0.0,
}


def premium_estimate(spot: float, days_to_expiry: float,
                     iv_pct: float = 14.0, kind: str = "CE") -> dict:
    """ATM premium ka BS model estimate. Real quote nahi hai."""
    strike = round(spot / 50.0) * 50.0
    prem = bs_price(spot, strike, days_to_expiry, iv_pct / 100.0, kind)
    return {
        "spot": spot,
        "strike": strike,
        "days_to_expiry": days_to_expiry,
        "iv_pct": iv_pct,
        "premium_points": round(prem, 2),
        "lot_cost": round(prem * LOT_SIZE, 2),
        "fits_5000_with_buffer": prem * LOT_SIZE + BUFFER_RUPEES <= CAPITAL,
        "source": "Black-Scholes model estimate, not a market quote",
    }


def spread_estimate(spot: float, days_to_expiry: float,
                    iv_pct: float = 14.0, width: int = 50,
                    kind: str = "CE") -> dict:
    """Debit spread ka model debit aur defined max loss/profit."""
    strike = round(spot / 50.0) * 50.0
    far = strike + width if kind == "CE" else strike - width
    iv = iv_pct / 100.0
    debit = bs_price(spot, strike, days_to_expiry, iv, kind) \
        - bs_price(spot, far, days_to_expiry, iv, kind)
    return {
        "width": width,
        "debit_points": round(debit, 2),
        "lot_debit": round(debit * LOT_SIZE, 2),
        "max_profit_gross": round((width - debit) * LOT_SIZE, 2),
        "max_loss_gross": round(debit * LOT_SIZE, 2),
        "source": "Black-Scholes model estimate, not a market quote",
    }


def round_trip_charges(premium_points: float, brokerage_flat: float,
                       legs: int = 2) -> float:
    """Round-trip charges. legs=2 naked, legs=4 debit spread.

    Spread ke far leg ka premium ATM se kam hota hai; yahan dono
    legs ko ATM premium par ginna thoda conservative hai, asal
    spread charges isse kuch kam honge (plan doc me ~Rs 119).
    """
    costs = CostModel(brokerage_flat=brokerage_flat, **STATUTORY_COSTS)
    one_leg = costs.order_charges("BUY", premium_points, LOT_SIZE) \
        + costs.order_charges("SELL", premium_points, LOT_SIZE)
    return round(one_leg * (legs / 2), 2)


def charges_comparison(premium_points: float = 100.0) -> dict:
    """Kotak vs normal, naked aur spread, ek hi premium par."""
    return {
        name: {
            "brokerage_per_order": flat,
            "naked_round_trip": round_trip_charges(premium_points, flat, 2),
            "spread_round_trip_approx": round_trip_charges(
                premium_points, flat, 4),
        }
        for name, flat in BROKERAGE_SCENARIOS.items()
    }


def risk_arithmetic() -> dict:
    """1-2% risk budget charges ke saamne kitna bachta hai."""
    normal = round_trip_charges(100.0, BROKERAGE_SCENARIOS["normal_rs20"], 2)
    spread = 118.78  # plan doc: ATM 91 / far 67.2 legs par asal hisaab
    return {
        "capital": CAPITAL,
        "risk_1pct": CAPITAL * 0.01,
        "risk_2pct_daily_cap": DAILY_LOSS_CAP,
        "weekly_cap": WEEKLY_LOSS_CAP,
        "monthly_review_stop": MONTHLY_REVIEW_STOP,
        "profit_lock": PROFIT_LOCK,
        "naked_charges_normal": normal,
        "gross_stop_left_at_2pct_naked": round(DAILY_LOSS_CAP - normal, 2),
        "gross_stop_left_at_2pct_spread": round(DAILY_LOSS_CAP - spread, 2),
        "hf_100_trades_charges": round(normal * 100, 2),
        "verdict": (
            "1% risk charges se chhota hai; 2% par gross stop "
            "noise-tight hai; spread charges cap se zyada hain. "
            "Paper only, live gate band hai."
        ),
    }


def live_gates(evidence: dict | None = None) -> dict:
    """Live jaane ke gates. Sab pure hon tabhi, warna no trade.

    evidence keys (sab optional, default = aaj ki sachai):
    paper_trades, expectancy_after_charges, worst_day,
    holdout_passed, real_premium_recording, capital_fit,
    broker_ready, owner_explicit_yes.
    """
    ev = {
        "paper_trades": 0,
        "expectancy_after_charges": None,
        "worst_day": None,
        "holdout_passed": False,
        "real_premium_recording": False,
        "capital_fit": False,
        "broker_ready": False,
        "owner_explicit_yes": False,
    }
    ev.update(evidence or {})
    gates = {
        "30plus_paper_trades": ev["paper_trades"] >= 30,
        "positive_expectancy_after_charges": (
            ev["expectancy_after_charges"] is not None
            and ev["expectancy_after_charges"] > 0),
        "worst_day_inside_cap": (
            ev["worst_day"] is not None
            and ev["worst_day"] >= -DAILY_LOSS_CAP),
        "sealed_holdout_passed_once": bool(ev["holdout_passed"]),
        "real_option_premium_recording": bool(
            ev["real_premium_recording"]),
        "debit_charges_buffer_fit_capital": bool(ev["capital_fit"]),
        "broker_ready_charges_verified": bool(ev["broker_ready"]),
        "owner_explicit_yes": bool(ev["owner_explicit_yes"]),
    }
    unmet = [name for name, ok in gates.items() if not ok]
    return {"gates": gates, "unmet": unmet, "live_allowed": not unmet}


def load_5k_config(path: str = CONFIG_PATH) -> SpreadConfig:
    """5k paper config load karo aur discipline pins check karo."""
    cfg = load_spread_config(path)
    if cfg.signal_mode != "expiry_week" or not cfg.skip_expiry_day:
        raise ValueError("5k paper bhi expiry-week hi hai, expiry day never")
    if cfg.capital != CAPITAL:
        raise ValueError("5k paper capital Rs 5,000 hi rahega")
    if cfg.max_trades_per_day != 1:
        raise ValueError("5k paper 1 trade/day hai, HF is capital par nahi")
    if cfg.max_daily_loss_rupees > DAILY_LOSS_CAP:
        raise ValueError("daily loss cap Rs 100 (2%) se upar nahi")
    if cfg.max_debit_points > MAX_DEBIT_POINTS:
        raise ValueError("debit cap Rs 69/share se upar nahi, buffer chahiye")
    est = round_trip_charges(cfg.max_debit_points,
                             BROKERAGE_SCENARIOS["normal_rs20"], 2)
    if cfg.per_trade_stop_rupees + est > cfg.max_daily_loss_rupees:
        raise ValueError("gross stop + charges daily cap ke andar hona chahiye")
    return cfg


def record_5k_day(df: pd.DataFrame,
                  cfg: SpreadConfig | None = None,
                  record_csv: Path | str = RECORD_CSV) -> dict:
    """Ek din ka 5k paper record: idempotent per date, paper only.

    Prices delayed spot + BS-model option values hain, record me
    waisa hi label hai. Zyadaatar Monday premium debit cap se upar
    hoga aur row no-trade hogi -- wahi is scale ka pehla saboot hai.
    """
    cfg = cfg or load_5k_config()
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
    row = {
        "date": date_str,
        "strategy": STRATEGY_NAME,
        "capital": int(CAPITAL),
        "trades": summary.get("trades", 0),
        "net_pnl": round(net, 2),
        "cumulative_net_pnl": 0.0,
        "daily_loss_cap": cfg.max_daily_loss_rupees,
        "source": "Yahoo ^NSEI 5m delayed, BS-model option prices, paper only",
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
