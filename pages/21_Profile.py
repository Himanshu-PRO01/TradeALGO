"""TradeALGO profile: identity, paper profit, strategies and research stats.

Numbers come only from real records: the owner sees the 90-day audit ledger
(audit_logs/*.csv) plus the NIFTY daily paper record; a guest sees only their
own session paper log and saved strategies. Nothing here is invented, and
the owner's record is never shown to a guest (PR #18 security rule).
"""
import csv
import glob
import html
import os

import streamlit as st

from algobot import ui
from algobot.appstate import is_owner_session, paper_scope, strategies_scope

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ui.setup("Profile", "👤")
ui.header(
    "My Profile",
    "Your TradeALGO identity, research preferences and progress — all stored for this session.",
    mode="research:Profile",
)

# Session-backed profile fields keep this page private to the current app session.
defaults = {
    "profile_name": "Guest",
    "profile_username": "@guest",
    "profile_bio": "Building, testing and improving systematic trading ideas.",
    "profile_market": "NIFTY / Indian Markets",
    "profile_style": "Systematic / rule-based",
    "profile_experience": "Learning & building",
}
for key, value in defaults.items():
    st.session_state.setdefault(key, value)

st.markdown(
    """
<style>
/* Dark glass, same system as every other page (no solid card, no
   decorative circle over text). */
.profile-hero {
    position:relative; overflow:hidden; padding:24px; border-radius:18px;
    border:1px solid rgba(255,255,255,.16);
    background:linear-gradient(150deg,rgba(23,32,51,.72),rgba(11,18,38,.62));
    -webkit-backdrop-filter:blur(14px) saturate(150%); backdrop-filter:blur(14px) saturate(150%);
    box-shadow:0 12px 34px rgba(0,0,0,.38),inset 0 1px 0 rgba(255,255,255,.14);
    color:#F2F6FF; margin:8px 0 18px;
}
.profile-avatar {
    width:72px; height:72px; border-radius:20px; display:flex; align-items:center; justify-content:center;
    background:linear-gradient(120deg,#2563EB,#14B8A6); color:#FFFFFF; font-size:28px; font-weight:900;
    box-shadow:0 10px 30px rgba(0,0,0,.35); margin-bottom:14px;
}
.profile-name {font-size:1.75rem;font-weight:850;margin:0 0 2px;color:#FFFFFF;}
.profile-handle {color:#A9BCD6;font-size:.95rem;margin-bottom:10px;}
.profile-bio {color:#D7E2F2;max-width:760px;line-height:1.55;font-size:1rem;}
.profile-chip {
    display:inline-block;padding:5px 11px;margin:8px 6px 0 0;border-radius:999px;
    border:1px solid rgba(255,255,255,.22);background:rgba(255,255,255,.08);
    color:#D7E2F2;font-size:.8rem;font-weight:700;
}
.profile-section {
    margin:24px 0 10px;font-size:1.1rem;font-weight:800;color:#F2F6FF;
}
.profile-stat {
    padding:16px;border:1px solid rgba(255,255,255,.16);border-radius:16px;
    background:linear-gradient(150deg,rgba(23,32,51,.72),rgba(11,18,38,.62));
    -webkit-backdrop-filter:blur(14px) saturate(150%); backdrop-filter:blur(14px) saturate(150%);
    box-shadow:0 12px 34px rgba(0,0,0,.32),inset 0 1px 0 rgba(255,255,255,.12);
    color:#F2F6FF; height:100%; box-sizing:border-box;
}
.profile-stat .label {color:#A9BCD6;font-size:.75rem;text-transform:uppercase;letter-spacing:.08em;line-height:1.4;}
.profile-stat .value {font-size:1.4rem;font-weight:800;margin-top:5px;color:#FFFFFF;line-height:1.3;overflow-wrap:break-word;}
@media (max-width:768px){
    .profile-hero{padding:18px;}
    .profile-stat{padding:13px;margin-bottom:10px;}
    .profile-stat .value{font-size:1.2rem;}
}
</style>
""",
    unsafe_allow_html=True,
)

initials = "".join(part[0] for part in st.session_state.profile_name.split()[:2]).upper() or "T"
owner = is_owner_session()

st.markdown(
    f"""
<div class="profile-hero">
  <div class="profile-avatar">{html.escape(initials)}</div>
  <div class="profile-name">{html.escape(str(st.session_state.profile_name))}</div>
  <div class="profile-handle">{html.escape(str(st.session_state.profile_username))}</div>
  <div class="profile-bio">{html.escape(str(st.session_state.profile_bio))}</div>
  <span class="profile-chip">📈 {html.escape(str(st.session_state.profile_market))}</span>
  <span class="profile-chip">⚙️ {html.escape(str(st.session_state.profile_style))}</span>
  <span class="profile-chip">🎯 {html.escape(str(st.session_state.profile_experience))}</span>
  <span class="profile-chip">{"🔑 Owner account" if owner else "👤 Guest · Paper account"}</span>
</div>
""",
    unsafe_allow_html=True,
)


def _read_csv_rows(path):
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    except OSError:
        return []


def _num(row, key):
    try:
        return float(row.get(key) or 0)
    except (TypeError, ValueError):
        return 0.0


def _stat_cards(cards):
    cols = st.columns(len(cards))
    for col, label, value in zip(cols, [c[0] for c in cards], [c[1] for c in cards]):
        with col:
            st.markdown(
                f'<div class="profile-stat"><div class="label">{label}</div>'
                f'<div class="value">{value}</div></div>',
                unsafe_allow_html=True,
            )


def _saved_strategy_names():
    try:
        with strategies_scope() as library:
            return [str(item.get("name") or "Untitled strategy") for item in library.list()]
    except Exception:
        return []


def _config_strategy_names():
    names = []
    try:
        import yaml
    except Exception:
        return names
    for path in sorted(glob.glob(os.path.join(_ROOT, "configs", "*.yaml"))):
        try:
            with open(path, encoding="utf-8") as fh:
                cfg = yaml.safe_load(fh)
            if isinstance(cfg, dict) and cfg.get("name"):
                names.append(str(cfg["name"]))
        except Exception:
            continue
    return names


st.markdown('<div class="profile-section">💰 Paper profit &amp; record</div>', unsafe_allow_html=True)
st.caption("Fake money only — paper trading record, koi real order nahi, profit guarantee nahi.")

if owner:
    ledger = _read_csv_rows(os.path.join(_ROOT, "audit_logs", "90_day_audit_ledger.csv"))
    audit_trades = _read_csv_rows(os.path.join(_ROOT, "audit_logs", "paper_trades_audit.csv"))
    nifty_rows = _read_csv_rows(os.path.join(_ROOT, "audit_logs", "nifty_paper_record.csv"))
    audit_net = sum(_num(r, "net_pnl") for r in audit_trades)
    nifty_net = sum(_num(r, "net_pnl") for r in nifty_rows)
    nifty_trades = sum(int(_num(r, "trades")) for r in nifty_rows)
    total_trades = len(audit_trades) + nifty_trades
    wins = sum(1 for r in audit_trades if _num(r, "net_pnl") > 0)
    if ledger or audit_trades or nifty_rows:
        _stat_cards([
            ("Total paper profit / loss", ui.inr(audit_net + nifty_net, sign=True)),
            ("Win rate", f"{wins / len(audit_trades) * 100:.0f}%" if audit_trades else "—"),
            ("Total paper trades", f"{total_trades:,}"),
            ("Days recorded", f"{len(ledger)} / 90"),
        ])
        if ledger:
            best = max(ledger, key=lambda r: _num(r, "daily_net_pnl"))
            worst = min(ledger, key=lambda r: _num(r, "daily_net_pnl"))
            _stat_cards([
                ("Best day", f"{ui.inr(_num(best, 'daily_net_pnl'), sign=True)} · {best.get('date', '')}"),
                ("Worst day", f"{ui.inr(_num(worst, 'daily_net_pnl'), sign=True)} · {worst.get('date', '')}"),
                ("90-day record P&L", ui.inr(audit_net, sign=True)),
                ("NIFTY strategy P&L", ui.inr(nifty_net, sign=True) if nifty_rows else "Abhi shuru nahi"),
            ])
            st.caption(
                f"Record {ledger[0].get('date', '')} se {ledger[-1].get('date', '')} tak "
                f"(Day {len(ledger)} of 90). Source: audit_logs daily paper record."
            )
        if st.button("📒 Poora 90-day record dekho", key="profile_open_record"):
            ui.safe_switch_page("pages/15_Paper_Trading.py")
    else:
        st.info("Abhi koi paper record nahi mila. Daily audit run ke baad pehla record yahan dikhega.")
else:
    try:
        with paper_scope() as log:
            session_trades = log.all_trades()
    except Exception:
        session_trades = None
    if session_trades is not None and not session_trades.empty:
        net = float(session_trades["net_pnl"].sum())
        wins = int((session_trades["net_pnl"] > 0).sum())
        days = session_trades["exit_time"].astype(str).str[:10].nunique()
        _stat_cards([
            ("Your paper profit / loss", ui.inr(net, sign=True)),
            ("Win rate", f"{wins / len(session_trades) * 100:.0f}%"),
            ("Paper trades", f"{len(session_trades):,}"),
            ("Days traded (session)", f"{days}"),
        ])
        _stat_cards([
            ("Best trade", ui.inr(float(session_trades["net_pnl"].max()), sign=True)),
            ("Worst trade", ui.inr(float(session_trades["net_pnl"].min()), sign=True)),
        ])
        st.caption("Ye sirf tumhare is session ka paper record hai — dusre kisi ka data nahi dikhta.")
    else:
        st.info(
            "Abhi tumhara koi paper trade record nahi hai. Paper Trading page par pehla "
            "paper run karo — profit/loss, win rate aur trades yahan dikhenge."
        )
        if st.button("📝 Paper Trading kholo", key="profile_open_paper"):
            ui.safe_switch_page("pages/15_Paper_Trading.py")

st.markdown('<div class="profile-section">🗂️ Your strategies</div>', unsafe_allow_html=True)
saved_names = _saved_strategy_names()
if owner:
    config_names = _config_strategy_names()
    all_names = config_names + [n for n in saved_names if n not in config_names]
    _stat_cards([
        ("Total strategies", f"{len(all_names)}"),
        ("Built-in / repo strategies", f"{len(config_names)}"),
        ("Saved by you", f"{len(saved_names)}"),
    ])
    if all_names:
        ui.show_table([{"#": i + 1, "Strategy": name} for i, name in enumerate(all_names)])
    else:
        st.caption("Abhi koi strategy nahi mili.")
else:
    sample_count = len(_config_strategy_names())
    _stat_cards([
        ("Your saved strategies", f"{len(saved_names)}"),
        ("Built-in sample strategies", f"{sample_count}"),
    ])
    if saved_names:
        ui.show_table([{"#": i + 1, "Strategy": name} for i, name in enumerate(saved_names)])
    else:
        st.caption(
            "Tumne abhi koi strategy save nahi ki. Strategy Builder me banao ya Backtest ke "
            "baad save karo — woh yahan list hogi. Built-in samples seekhne ke liye hain."
        )
    if st.button("🧠 Strategy Builder kholo", key="profile_open_builder"):
        ui.safe_switch_page("pages/10_Strategy_Builder.py")

st.markdown('<div class="profile-section">📊 Session activity</div>', unsafe_allow_html=True)
result = st.session_state.get("result")
bt_trades = int(result.metrics.get("trades", 0)) if result is not None else 0
bt_pnl = float(result.metrics.get("net_pnl", 0)) if result is not None else 0
variants = int(st.session_state.get("variants_tried", 0) or 0)
_stat_cards([
    ("Backtest trades (session)", f"{bt_trades:,}"),
    ("Latest backtest P&L", ui.inr(bt_pnl, sign=True) if bt_pnl else "₹0"),
    ("Variants tested", f"{variants:,}"),
])

st.markdown('<div class="profile-section">✏️ Profile settings</div>', unsafe_allow_html=True)

left, right = st.columns(2)
with left:
    st.text_input("Display name", key="profile_name")
    st.text_input("Username", key="profile_username")
    st.text_area("Bio", key="profile_bio", height=110)
with right:
    st.selectbox(
        "Primary market",
        ["NIFTY / Indian Markets", "BANKNIFTY", "Equities", "F&O", "Crypto", "Global Markets"],
        key="profile_market",
    )
    st.selectbox(
        "Trading approach",
        ["Systematic / rule-based", "Discretionary", "Quantitative", "Learning / experimental"],
        key="profile_style",
    )
    st.selectbox(
        "Experience",
        ["Learning & building", "Beginner", "Intermediate", "Advanced"],
        key="profile_experience",
    )

if st.button("💾 Save profile for this session", key="profile_save"):
    st.success("Saved for this browser session. It resets when the session ends — export anything you want to keep.")

st.markdown('<div class="profile-section">🧭 Your research journey</div>', unsafe_allow_html=True)

steps = [
    ("01", "Build", "Create measurable trading rules.", "pages/10_Strategy_Builder.py"),
    ("02", "AI Research", "Use the AI Strategy Agent to inspect the idea.", "pages/20_AI_Strategy_Agent.py"),
    ("03", "Backtest", "Replay the strategy against historical prices.", "pages/05_Backtest.py"),
    ("04", "Reality Check", "Challenge the result before moving forward.", "pages/06_Reality_check.py"),
]
cols = st.columns(4)
for col, (num, title, desc, path) in zip(cols, steps):
    with col:
        st.markdown(
            f'<div class="ab-nav-card"><div class="icon">{num}</div><h4>{title}</h4><p>{desc}</p></div>',
            unsafe_allow_html=True,
        )
        if st.button(f"Open {title}", key=f"profile_open_{num}", width="stretch"):
            ui.safe_switch_page(path)

st.markdown('<div class="profile-section">🔐 Account & safety</div>', unsafe_allow_html=True)
st.info(
    "Profile preferences are stored in your current Streamlit session. "
    "TradeALGO's profile page does not ask for broker passwords or API secrets."
)

ui.footer_note()
