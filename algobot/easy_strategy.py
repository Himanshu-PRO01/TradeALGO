"""Simple strategy wizard: ready-made ideas, one-click real-data test.

This module only turns the wizard choices into a normal backtest config and
explains the result in simple English. The test itself is run by the same
backtest engine as the rest of TradeALGO, on real historical Nifty prices,
with brokerage, STT, exchange charges, GST and slippage deducted. No number
is invented here, and there is no practice-data fallback: if real data
cannot be loaded, the page must say so and run nothing.
"""
from __future__ import annotations

from .strategy_library import TEMPLATES

EASY_TEMPLATES: dict[str, dict] = {
    "trend": {
        "title": "📈 Going up — go with it",
        "line": "Buy when the price is rising. Get out when the trend turns.",
        "template": "ema_crossover",
        "params": {"fast": 9, "slow": 20},
    },
    "dip": {
        "title": "🛒 Price fell a lot — buy the dip",
        "line": "Buy after a sharp fall. Sell when the price recovers.",
        "template": "rsi_reversion",
        "params": {"period": 14, "oversold": 30, "overbought": 70},
    },
    "breakout": {
        "title": "🚀 Broke the wall — catch the run",
        "line": "Buy when the price breaks its recent high and keeps moving.",
        "template": "donchian_breakout",
        "params": {"period": 20},
    },
    "morning": {
        "title": "🌅 Morning range breakout",
        "line": "If the first 15 minutes' range breaks, go in that direction.",
        "template": "orb_breakout",
        "params": {"minutes": 15},
    },
}

EASY_RISK: dict[str, dict] = {
    "safe": {"title": "🐢 Safe", "line": "Fewer trades, smaller risk.",
             "stop_pct": 0.3, "target_pct": 0.6, "max_trades": 2},
    "normal": {"title": "🚶 Normal", "line": "The middle road.",
               "stop_pct": 0.5, "target_pct": 1.0, "max_trades": 3},
    "fast": {"title": "🐇 Fast", "line": "More trades, and more charges too.",
             "stop_pct": 0.25, "target_pct": 0.5, "max_trades": 6},
}

EASY_CAPITALS = [5000, 10000, 50000, 100000]


def card_label(title: str, line: str) -> str:
    """Button label with the title on its own line above the explanation.

    A single "\n" in a Streamlit button label renders as a space, so the
    title and line looked stuck together on one line. A blank line makes
    two markdown paragraphs: bold title first, explanation below it.
    """
    return f"**{title}**\n\n{line}"


def build_easy_config(template_key: str, risk_key: str, capital: int) -> dict:
    """Wizard choices -> normal backtest config (for validate_config)."""
    if template_key not in EASY_TEMPLATES:
        raise ValueError(f"Unknown easy template: {template_key}")
    if risk_key not in EASY_RISK:
        raise ValueError(f"Unknown easy risk style: {risk_key}")
    capital = int(capital)
    if capital <= 0:
        raise ValueError("Capital must be more than zero")
    choice = EASY_TEMPLATES[template_key]
    risk = EASY_RISK[risk_key]
    params = TEMPLATES[choice["template"]].build(**choice["params"])
    return {
        "name": f"easy_{template_key}_{risk_key}",
        "capital": capital,
        "strategy": {
            "name": "rules",
            "params": params,
            # 1 unit of the index level: profit/loss is in index points,
            # shown as rupees per unit. This is an idea test, not a lot
            # order, and the page says so next to the result.
            "quantity": 1,
            "allow_short": False,
            "stop_loss_pct": risk["stop_pct"],
            "target_pct": risk["target_pct"],
        },
        "risk": {
            # Daily loss cap: 2% of capital, at least Rs 100.
            "max_daily_loss": max(100, round(capital * 0.02)),
            "max_trades_per_day": risk["max_trades"],
            "max_position_value": None,
            "trading_start": "09:20",
            "no_new_entries_after": "14:45",
            "square_off_time": "15:15",
        },
    }


def _rs(value: float) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}₹{abs(value):,.0f}"


def data_proof_lines(bars: int, start: str, end: str, last_close: float) -> list[str]:
    """Proof of what was actually tested, shown above every result.

    Real source, real candle count, real date range, real last price -- so
    nobody has to take the result on trust.
    """
    return [
        f"📡 <b>Data:</b> real Nifty 50 prices from Yahoo Finance (delayed, not live)",
        f"🕯️ <b>Candles tested:</b> {bars:,} candles of 5 minutes each",
        f"📅 <b>Period:</b> {start} to {end}",
        f"💹 <b>Last Nifty price in this data:</b> {last_close:,.2f}",
    ]


def simple_result_lines(metrics: dict) -> list[str]:
    """Backtest metrics -> simple English lines. Honest, no decoration."""
    trades = int(metrics.get("trades") or 0)
    net = float(metrics.get("net_pnl") or 0.0)
    gross = float(metrics.get("gross_pnl") or 0.0)
    costs = float(metrics.get("total_costs") or 0.0)
    win_rate = metrics.get("win_rate_pct")
    worst_fall = float(metrics.get("max_drawdown") or 0.0)

    if trades == 0:
        return [
            "😴 <b>No trades happened.</b> The buy signal never appeared in this data.",
            "Try another idea, or test on a longer period.",
        ]

    lines = []
    if net > 0:
        lines.append(f"✅ <b>Profit: {_rs(net)}</b> (after all charges)")
    elif net < 0:
        lines.append(f"❌ <b>Loss: {_rs(net)}</b> (after all charges)")
    else:
        lines.append("😐 <b>No profit, no loss.</b> The money stayed the same.")
    lines.append(f"🔁 <b>{trades} trades</b> happened in total.")
    won = metrics.get("won_trades")
    if won is None and win_rate is not None:
        won = round(trades * float(win_rate) / 100.0)
    if won is not None:
        won = int(won)
        lines.append(f"🏆 <b>{won} won</b> and {trades - won} lost.")
    lines.append(f"📊 Before charges the result was <b>{_rs(gross)}</b>.")
    lines.append(f"🧾 Charges took <b>{_rs(costs)}</b> "
                 "(brokerage, STT, exchange fees, GST and slippage).")
    if worst_fall < 0:
        lines.append(f"📉 The worst fall in between was <b>{_rs(worst_fall)}</b>.")
    if net > 0 and trades < 30:
        lines.append("⚠️ Too few trades, so this proof is weak. "
                     "Test on more data before feeling happy.")
    elif net > 0:
        lines.append("👍 Worth watching in paper trading next. "
                     "Still, profit is never guaranteed.")
    elif net < 0:
        lines.append("🛑 This idea did not make money on this data. "
                     "Putting real money on it would be wrong.")
    return lines


TRADE_HEADINGS = {
    "entry_time": "Bought at", "exit_time": "Sold at",
    "entry_price": "Buy price", "exit_price": "Sell price",
    "gross_pnl": "Before charges (₹)", "costs": "Charges (₹)",
    "net_pnl": "Final profit/loss (₹)", "exit_reason": "Why it closed",
}


def format_trades_table(trades):
    """Trade list for normal people: simple headings, 2-decimal money."""
    table = trades.copy()
    for col in ("entry_price", "exit_price", "gross_pnl", "costs", "net_pnl"):
        if col in table.columns:
            table[col] = table[col].astype(float).round(2)
    for col in ("entry_time", "exit_time"):
        if col in table.columns:
            table[col] = table[col].astype(str).str.slice(0, 16)
    if "exit_reason" in table.columns:
        table["exit_reason"] = (table["exit_reason"].astype(str)
                                .str.replace("_", " ", regex=False))
    return table.rename(columns=TRADE_HEADINGS)
