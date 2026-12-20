"""Baccho jaisa simple strategy wizard: ready templates + simple result.

Ye module sirf choices ko ek normal backtest config me badalta hai aur
result ko simple Hinglish me samjhata hai. Asal test wahi purana engine
karta hai (charges ke saath) -- yahan koi number invent nahi hota.
"""
from __future__ import annotations

from .strategy_library import TEMPLATES

# key -> (bada naam, ek line me matlab, template key, template params)
EASY_TEMPLATES: dict[str, dict] = {
    "trend": {
        "title": "📈 Upar ja raha hai, saath chalo",
        "line": "Price upar ki taraf badhe toh kharido, trend palte toh bahar.",
        "template": "ema_crossover",
        "params": {"fast": 9, "slow": 20},
    },
    "dip": {
        "title": "🛒 Sasta mila, kharid lo",
        "line": "Price zyada gir jaye toh kharido, wapas upar aaye toh becho.",
        "template": "rsi_reversion",
        "params": {"period": 14, "oversold": 30, "overbought": 70},
    },
    "breakout": {
        "title": "🚀 Deewar todi, daud pakdo",
        "line": "Price purani unchai tode toh kharido, momentum ke saath chalo.",
        "template": "donchian_breakout",
        "params": {"period": 20},
    },
    "morning": {
        "title": "🌅 Subah ki range todi",
        "line": "Subah ke pehle 15 minute ki range toote, usi disha me jao.",
        "template": "orb_breakout",
        "params": {"minutes": 15},
    },
}

# key -> (naam, matlab, stop %, target %, roz max trades)
EASY_RISK: dict[str, dict] = {
    "safe": {"title": "🐢 Safe", "line": "Kam trades, chhota risk.",
             "stop_pct": 0.3, "target_pct": 0.6, "max_trades": 2},
    "normal": {"title": "🚶 Normal", "line": "Beech wala raasta.",
               "stop_pct": 0.5, "target_pct": 1.0, "max_trades": 3},
    "fast": {"title": "🐇 Fast", "line": "Zyada trades, charges bhi zyada.",
             "stop_pct": 0.25, "target_pct": 0.5, "max_trades": 6},
}

EASY_CAPITALS = [5000, 10000, 50000, 100000]


def build_easy_config(template_key: str, risk_key: str, capital: int) -> dict:
    """Wizard choices -> normal backtest config (validate_config ke liye)."""
    if template_key not in EASY_TEMPLATES:
        raise ValueError(f"Unknown easy template: {template_key}")
    if risk_key not in EASY_RISK:
        raise ValueError(f"Unknown easy risk style: {risk_key}")
    capital = int(capital)
    if capital <= 0:
        raise ValueError("Capital 0 se bada hona chahiye")
    choice = EASY_TEMPLATES[template_key]
    risk = EASY_RISK[risk_key]
    params = TEMPLATES[choice["template"]].build(**choice["params"])
    return {
        "name": f"easy_{template_key}_{risk_key}",
        "capital": capital,
        "strategy": {
            "name": "rules",
            "params": params,
            "quantity": 1,
            "allow_short": False,
            "stop_loss_pct": risk["stop_pct"],
            "target_pct": risk["target_pct"],
        },
        "risk": {
            # Roz ka loss cap: capital ka 2%, kam se kam Rs 100.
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


def simple_result_lines(metrics: dict) -> list[str]:
    """Backtest metrics -> simple Hinglish lines. Sach, bina sajawat ke."""
    trades = int(metrics.get("trades") or 0)
    net = float(metrics.get("net_pnl") or 0.0)
    costs = float(metrics.get("total_costs") or 0.0)
    win_rate = metrics.get("win_rate_pct")
    worst_fall = float(metrics.get("max_drawdown") or 0.0)

    if trades == 0:
        return [
            "😴 **Koi trade nahi hua.** Is data me kharidne ka signal hi nahi mila.",
            "Dusra template try karo, ya zyada purana data lo.",
        ]

    lines = []
    if net > 0:
        lines.append(f"✅ **Profit hua: {_rs(net)}** (charges katne ke baad)")
    elif net < 0:
        lines.append(f"❌ **Loss hua: {_rs(net)}** (charges katne ke baad)")
    else:
        lines.append("😐 **Na profit, na loss.** Paisa wahi ka wahi raha.")
    lines.append(f"🔁 Kul **{trades} trades** hue.")
    if win_rate is not None:
        jeete = round(trades * float(win_rate) / 100.0)
        lines.append(f"🏆 Unme se lagbhag **{jeete} jeete**, {trades - jeete} haare.")
    lines.append(f"🧾 Charges me **{_rs(costs)}** kat gaye.")
    if worst_fall < 0:
        lines.append(f"📉 Beech me sabse buri girwat **{_rs(worst_fall)}** ki thi.")
    if net > 0 and trades < 30:
        lines.append("⚠️ Trades kam hain, isliye ye saboot kamzor hai. "
                     "Khush hone se pehle aur data par test karo.")
    elif net > 0:
        lines.append("👍 Aage paper trading me dekhne layak hai. "
                     "Phir bhi profit ki guarantee kabhi nahi hoti.")
    elif net < 0:
        lines.append("🛑 Ye idea is data par paisa nahi banaya. "
                     "Asli paisa lagana galat hoga.")
    return lines
