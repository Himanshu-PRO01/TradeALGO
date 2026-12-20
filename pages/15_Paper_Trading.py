"""Paper Trading: run your saved strategy against real (delayed) prices and
log what it would have done. This is the step between Backtest and ever
touching real money -- it never places an order or connects to a broker.
"""
import os

import streamlit as st

from algobot import ui
from algobot.appstate import is_owner_session, kill_switch_scope, paper_scope
from algobot.config import ConfigError, load_config, validate_config
from algobot.live_data import INTERVALS, MARKETS, LiveDataError, fetch_ohlc
from algobot.paper_trading import evaluate, log_new_trades, run_key_for, split_open_and_closed

ui.setup("Paper Trading", "📝")
ui.header(
    "Paper Trading",
    "Runs your saved strategy against real market prices and writes down what it would have done, "
    "with no money and no broker involved. This is the honest middle step before Live Trading: a "
    "backtest can look great on data it already knows; this checks the same rules against prices "
    "as they actually arrive.",
    mode="execution:Paper Trading",
)

with kill_switch_scope() as switch:
    ks_status = switch.status()

    owner = is_owner_session()
    st.subheader("Kill switch")
    st.caption(
        "This is the same shared switch that will gate Live Trading once live trading is deliberately enabled. "
        "Proving it stops NEW paper entries correctly here, before it is ever load-bearing for real money."
    )
    if ks_status["halted"]:
        st.error("🛑 Trading is halted by the owner. New paper entries are paused.")
        if owner and st.button("▶️ Resume trading", key="ks_resume"):
            switch.resume(by="manual")
            st.rerun()
    else:
        st.success("🟢 Not halted -- new paper entries are being evaluated normally.")
        if owner:
            with st.form("ks_halt_form"):
                reason = st.text_input("Reason (shown in the log)", key="ks_halt_reason")
                halt_now = st.form_submit_button("🛑 Halt everything now")
            if halt_now:
                switch.halt(reason or "no reason given", by="manual")
                st.rerun()
    if owner:
        with st.expander("Kill switch history"):
            hist = switch.history()
            if not hist.empty:
                ui.show_table(hist)
            else:
                st.caption("No halts or resumes recorded yet.")
    else:
        st.caption("🔒 Kill-switch controls are owner-only. Your paper log below is private to this session.")

configs_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "configs")
available_configs = sorted([f for f in os.listdir(configs_dir) if f.endswith(".yaml")])
default_ix = available_configs.index("conservative_10k_options.yaml") if "conservative_10k_options.yaml" in available_configs else 0

raw = st.session_state.get("last_raw")
options_list = (["Session Backtest Strategy"] + available_configs) if raw else available_configs
cfg_choice = st.selectbox(
    "Strategy Configuration",
    options_list,
    index=0 if raw else default_ix,
    key="paper_strategy_select",
)

try:
    if raw is not None and cfg_choice == "Session Backtest Strategy":
        base_cfg = validate_config(raw)
        st.info("Using the strategy from your last Backtest session.")
    else:
        chosen_path = os.path.join(configs_dir, cfg_choice)
        base_cfg = load_config(chosen_path)
        st.info(f"Using strategy: `{base_cfg.get('name', cfg_choice)}` (Capital: ₹{base_cfg.get('capital', 10000):,}, Risk SL: {base_cfg.get('strategy', {}).get('stop_loss_pct', 0.25)}%)")
except ConfigError as exc:
    st.error(f"The settings are not valid: {exc}")
    st.stop()

c1, c2 = st.columns(2)
symbol_label = c1.selectbox("Market", list(MARKETS), key="paper_symbol")
interval_label = c2.selectbox("Timeframe", list(INTERVALS), index=1, key="paper_interval")

st.caption(
    "Free Yahoo Finance data, typically 15-20 minutes delayed, with a limited look-back window "
    "(a few days for 5-minute bars). Trades that finish inside that window are saved permanently "
    "below, so history builds up over time even though the feed's own memory is short. If you never "
    "check in during a stretch longer than the window, whatever happened in that gap is missed -- "
    "that is a limit of the free feed, not of the log."
)


@st.cache_data(ttl=30, show_spinner=False)
def cached_ohlc(ticker: str, interval: str, period: str):
    return fetch_ohlc(ticker, interval, period)


ticker = MARKETS[symbol_label]
yf_interval, yf_period = INTERVALS[interval_label]

try:
    df = cached_ohlc(ticker, yf_interval, yf_period)
except LiveDataError as exc:
    st.error(str(exc))
    st.stop()

run_key = run_key_for(base_cfg, symbol_label, interval_label)

if ks_status["halted"]:
    # The kill switch actually blocks here: no new evaluation, no new trades logged --
    # the same behaviour real order placement will follow once this gates live money.
    open_snapshot, closed = None, None
    st.warning("New evaluation is paused while the kill switch is on. Showing history saved before the halt.")
else:
    result = evaluate(base_cfg, df)
    open_snapshot, closed = split_open_and_closed(result)

with paper_scope() as log:
    added = log_new_trades(log, run_key, symbol_label, closed) if closed is not None else 0
    if added and closed is not None and not closed.empty:
        from algobot.learning import analyze_and_learn_from_trades
        analyze_and_learn_from_trades(closed)
    summary = log.summary(run_key)
    history = log.all_trades(run_key)

    if st.button("🔄 Refresh now", key="paper_refresh"):
        cached_ohlc.clear()
        st.rerun()

    if added:
        st.success(f"{added} newly finished paper trade(s) is session ke paper log me record hue (duplicate dobara nahi judte).")

    st.subheader("Right now")
    if ks_status["halted"]:
        st.markdown(ui.card("Status frozen by kill switch", "No new checks are running, so this may be stale. Resume to get a current read.", "⏸️"), unsafe_allow_html=True)
    elif open_snapshot:
        side = open_snapshot["side"]
        st.markdown(
            ui.card(
                f"Open paper position: {side}",
                f"Entered at {open_snapshot['entry_price']:.2f} on {open_snapshot['entry_time']}. "
                f"Marked at {open_snapshot['exit_price']:.2f} as of the latest bar -- not a real exit yet.",
                "🟢" if side == "LONG" else "🔴",
            ),
            unsafe_allow_html=True,
        )
    else:
        st.markdown(ui.card("No open paper position", "The strategy is flat right now.", "⚪"), unsafe_allow_html=True)

    st.subheader("Track record so far")
    ui.ticker([
        ("Paper trades logged", summary["trades"], None),
        ("Net (paper) Rs", ui.inr(summary["net"], sign=True) if summary["trades"] else "--", ui.tone(summary["net"]) if summary["trades"] else None),
        ("Win rate", f"{summary['win_rate_pct']:.0f}%" if summary["win_rate_pct"] is not None else "--", None),
        ("Best / worst Rs", f"{summary['best']:,.0f} / {summary['worst']:,.0f}" if summary["trades"] else "--", None),
    ])

    if not history.empty:
        ui.show_table(history.sort_values("exit_time", ascending=False))
    else:
        st.caption("Is session ke log me abhi koi finished trade nahi hai (ye upar wala session log hai). ""Neeche 90-Day Paper Record alag hai -- wo daily audit ka record hai, isliye wahan trades dikh sakte hain.")

    from algobot.learning import load_memory
    mem_lessons = load_memory().get("lessons", [])
    if mem_lessons:
        with st.expander(f"🧠 System Learning & Mistakes Memory ({len(mem_lessons)} lessons logged)", expanded=True):
            for l in mem_lessons:
                st.markdown(f"**[{l.get('category','').upper()}] {l.get('message','')}**")
                st.caption(f"Evidence: {l.get('evidence','')} · Action: `{l.get('action','')}` · Confidence: {l.get('confidence','')}")

    with st.expander("Reset this paper log"):
        st.caption("Clears logged paper trades for this exact strategy + market + timeframe combination only.")
        confirm = st.checkbox("I understand this deletes that history and cannot be undone.", key="paper_reset_confirm")
        if st.button("Delete this paper log", disabled=not confirm, key="paper_reset_btn"):
            log.reset(run_key)
            st.rerun()


# ---------------------------------------------------------------------------
# 90-Day Paper Record: the daily audit ledger written by
# run_90day_logger.py (Mon-Fri workflow) into audit_logs/*.csv.
# Restored from git history after the cleanup untracked audit_logs/.
# ---------------------------------------------------------------------------
st.divider()
st.subheader("📒 90-Day Paper Record")
st.caption(
    "Har trading din ka paper-trade record, jo daily audit script "
    "(run_90day_logger.py) market close ke baad likhta hai. "
    "Ye nakli paisa hai -- koi real order nahi. "
    "Record audit_logs/90_day_audit_ledger.csv me rehta hai aur har din badhta hai."
)
import csv as _csv

_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ledger_path = os.path.join(_root, "audit_logs", "90_day_audit_ledger.csv")
_trades_path = os.path.join(_root, "audit_logs", "paper_trades_audit.csv")


def _read_csv_rows(path):
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            return list(_csv.DictReader(fh))
    except OSError:
        return []


_ledger = _read_csv_rows(_ledger_path)
_paper_trades = _read_csv_rows(_trades_path)
if _ledger:
    _last = _ledger[-1]
    _net = sum(float(r.get("net_pnl") or 0) for r in _paper_trades)
    _wins = sum(1 for r in _paper_trades if float(r.get("net_pnl") or 0) > 0)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Days recorded", f"{len(_ledger)} / 90")
    c2.metric("Paper trades", str(len(_paper_trades)))
    c3.metric("Win rate", f"{(_wins / len(_paper_trades) * 100):.0f}%" if _paper_trades else "-")
    c4.metric("Total net P&L (Rs)", f"{_net:,.0f}")
    st.caption(
        f"Record {_ledger[0].get('date', '')} se {_last.get('date', '')} tak. "
        "Daily workflow (Mon-Fri, market close ke baad) nayi row jodta hai. "
        "Cumulative P&L ledger ka running total hai: jis din workflow chala hi nahi "
        "(weekend/holiday/missed run) us din ki row nahi hai, aur agle run par "
        "cumulative ek saath jump kar sakta hai -- ye display bug nahi, record ka gap hai."
    )
    ui.show_table([
        {
            "Day": r.get("day_index", ""),
            "Date": r.get("date", ""),
            "Strategy": r.get("strategy", ""),
            "Symbol": r.get("symbol", ""),
            "Daily net P&L (Rs)": r.get("daily_net_pnl", ""),
            "Trades": r.get("trade_count", ""),
            "Cumulative P&L (Rs)": r.get("cumulative_net_pnl", ""),
        }
        for r in reversed(_ledger)
    ])
    if _paper_trades:
        with st.expander(f"Saare paper trades ({len(_paper_trades)})"):
            ui.show_table(list(reversed(_paper_trades)))
else:
    st.caption(
        "Abhi koi 90-day record nahi mila. Daily audit workflow "
        "(Mon-Fri 15:45 IST) chalne par pehli row yahan dikhegi."
    )


_nifty_rows = _read_csv_rows(os.path.join(_root, "audit_logs", "nifty_paper_record.csv"))
st.markdown("**NIFTY Rs 10k strategy -- daily paper record** (Rs 300/day loss cap, fake money)")
if _nifty_rows:
    ui.show_table([
        {
            "Date": r.get("date", ""),
            "Trades": r.get("trades", ""),
            "Net P&L (Rs)": r.get("net_pnl", ""),
            "Cumulative (Rs)": r.get("cumulative_net_pnl", ""),
        }
        for r in reversed(_nifty_rows)
    ])
    st.caption("Source: real delayed NIFTY prices, model option prices. Paper only -- profit guarantee nahi.")
else:
    st.caption("NIFTY strategy ka pehla daily paper record agle trading din ke audit run ke baad yahan dikhega.")

st.info(
    "This page never places, modifies, or cancels a broker order -- it only replays your strategy's "
    "own rules against real prices and writes the result down. Real execution stays where it is: "
    "locked in Live Trading."
)
ui.workflow_nav("paper")
ui.footer_note("Paper trading uses delayed, free market data. It never places an order or connects to a broker.")
