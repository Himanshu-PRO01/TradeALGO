"""Strategy banana baccho jaisa simple: 3 step wizard, ek click test.

Upar easy wizard hai (ready template chuno, paisa/risk chuno, test karo).
Purane advanced options neeche band expander me hain -- delete kuch nahi
hua, sirf chhupa diya hai taaki pehle screen par confusion na ho.
"""
import glob
import json
import os

import streamlit as st
import yaml

from algobot import ui
from algobot.ai_strategy_agent import StrategyAgent
from algobot.appstate import strategies_scope
from algobot.chart_facts import chart_facts, describe_chart_facts
from algobot.charts import candlestick
from algobot.config import ConfigError
from algobot.data import generate_sample_data
from algobot.easy_strategy import (
    EASY_CAPITALS,
    EASY_RISK,
    EASY_TEMPLATES,
    build_easy_config,
    simple_result_lines,
)
from algobot.live_data import INTERVALS, MARKETS, LiveDataError, fetch_ohlc
from algobot.runner import run_from_dict

ui.setup("Strategy Builder", "🧠")
ui.header(
    "Strategy Banao — 3 Step Me",
    "Koi coding nahi, koi mushkil shabd nahi. Template chuno, test karo, result simple bhasha me dekho. "
    "Ye page order nahi lagata, sirf purane price par test karta hai.",
    mode="research:Strategy",
)

# Bade button, bade akshar -- phone par bhi aaram se tap ho.
st.markdown(
    """
    <style>
    div[data-testid="stButton"] > button {
        min-height: 64px; font-size: 1.15rem; font-weight: 700;
        border-radius: 16px; white-space: normal; line-height: 1.3;
    }
    .easy-step { font-size: 1.6rem; font-weight: 800; margin: 0.4rem 0; }
    .easy-line { font-size: 1.1rem; opacity: 0.9; }
    </style>
    """,
    unsafe_allow_html=True,
)

step = int(st.session_state.get("easy_step", 1))
st.progress(step / 3, text=f"Step {step} / 3")

# ------------------------------------------------------------------ step 1
if step == 1:
    st.markdown('<div class="easy-step">1️⃣ Kaunsa idea try karna hai?</div>', unsafe_allow_html=True)
    st.markdown('<div class="easy-line">Ek card chuno. Galat chuna toh koi baat nahi, '
                'wapas aakar badal sakte ho.</div>', unsafe_allow_html=True)
    keys = list(EASY_TEMPLATES)
    for row in (keys[:2], keys[2:]):
        cols = st.columns(len(row))
        for col, key in zip(cols, row):
            choice = EASY_TEMPLATES[key]
            with col:
                picked = st.session_state.get("easy_template") == key
                if st.button(f"{choice['title']}\n{choice['line']}",
                             key=f"easy_tpl_{key}", width="stretch",
                             type="primary" if picked else "secondary"):
                    st.session_state["easy_template"] = key
                    st.session_state["easy_step"] = 2
                    st.rerun()

# ------------------------------------------------------------------ step 2
elif step == 2:
    choice = EASY_TEMPLATES[st.session_state.get("easy_template", "trend")]
    st.markdown('<div class="easy-step">2️⃣ Kitna paisa aur kitna risk?</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="easy-line">Tumhara idea: <b>{choice["title"]}</b></div>',
                unsafe_allow_html=True)

    st.markdown("### 💰 Test ke liye kitna nakli paisa?")
    cols = st.columns(len(EASY_CAPITALS))
    for col, amount in zip(cols, EASY_CAPITALS):
        with col:
            picked = int(st.session_state.get("easy_capital", 5000)) == amount
            if st.button(f"₹{amount:,}", key=f"easy_cap_{amount}", width="stretch",
                         type="primary" if picked else "secondary"):
                st.session_state["easy_capital"] = amount
                st.rerun()

    st.markdown("### 🎚️ Risk kitna lena hai?")
    cols = st.columns(len(EASY_RISK))
    for col, (key, risk) in zip(cols, EASY_RISK.items()):
        with col:
            picked = st.session_state.get("easy_risk", "normal") == key
            if st.button(f"{risk['title']}\n{risk['line']}", key=f"easy_risk_{key}",
                         width="stretch", type="primary" if picked else "secondary"):
                st.session_state["easy_risk"] = key
                st.rerun()

    st.caption("Roz ka loss ek had se zyada nahi hoga, test apne aap ruk jayega. "
               "Charges bhi hisaab me lagenge, bilkul asli trade ki tarah.")
    back, nxt = st.columns(2)
    if back.button("⬅️ Peeche", key="easy_back_2", width="stretch"):
        st.session_state["easy_step"] = 1
        st.rerun()
    if nxt.button("Aage badho ➡️", key="easy_next_2", width="stretch", type="primary"):
        st.session_state["easy_step"] = 3
        st.rerun()

# ------------------------------------------------------------------ step 3
else:
    template_key = st.session_state.get("easy_template", "trend")
    risk_key = st.session_state.get("easy_risk", "normal")
    capital = int(st.session_state.get("easy_capital", 5000))
    choice = EASY_TEMPLATES[template_key]
    st.markdown('<div class="easy-step">3️⃣ Test karo</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="easy-line">{choice["title"]} · {EASY_RISK[risk_key]["title"]} risk · '
        f'₹{capital:,} nakli paisa · Nifty ke purane price par</div>',
        unsafe_allow_html=True,
    )
    if st.button("▶️ TEST KARO", key="easy_run", width="stretch", type="primary"):
        with st.spinner("Purane price par test chal raha hai..."):
            try:
                prices = fetch_ohlc(MARKETS["Nifty 50"], "5m", "1mo")
                label = "Asli purana Nifty data (delayed, live nahi)"
            except LiveDataError:
                prices = generate_sample_data(days=60, seed=42)
                label = "Practice data (nakli price) — asli data nahi mila, "
                label += "is result par bharosa mat karo"
            try:
                result = run_from_dict(build_easy_config(template_key, risk_key, capital), prices)
                st.session_state["easy_result"] = result.metrics
                st.session_state["easy_result_label"] = label
            except (ConfigError, ValueError) as exc:
                st.error(f"Test nahi chal paya: {exc}")

    metrics = st.session_state.get("easy_result")
    if metrics:
        st.markdown("### 📋 Result simple bhasha me")
        st.caption(st.session_state.get("easy_result_label", ""))
        for line in simple_result_lines(metrics):
            st.markdown(f'<div class="easy-line">{line}</div>', unsafe_allow_html=True)
        st.caption("Ye purane price ka test hai. Aage bhi aisa hi hoga, iski koi guarantee nahi.")

    back, again = st.columns(2)
    if back.button("⬅️ Peeche", key="easy_back_3", width="stretch"):
        st.session_state["easy_step"] = 2
        st.rerun()
    if again.button("🔄 Dusra idea try karo", key="easy_restart", width="stretch"):
        st.session_state["easy_step"] = 1
        st.session_state.pop("easy_result", None)
        st.rerun()

st.divider()

# ------------------------------------------------------- advanced (chhupa hua)
with st.expander("🔧 Advanced options (purana wala hissa — chart, apne rules, saved strategies)",
                 expanded=False):
    st.info("Build the rule first. The next step is to test it on historical data before considering any live use.")

    with st.expander("📘 How to Build a Strategy", expanded=False):
        st.markdown("**A strategy is a rule precise enough that TradeALGO can evaluate it bar by bar.** "
                    "If you cannot describe the rule precisely, it is not ready to backtest yet.")
        st.markdown("#### 7-point checklist")
        checklist = [
            ("1. Instrument & timeframe", "What exactly are you trading and on what candle size?"),
            ("2. Entry rule", "Define the exact condition that opens a position. Avoid phrases like “looks bullish.”"),
            ("3. Exit rule", "Define the measurable condition that closes the position apart from stop-loss/target."),
            ("4. Stop-loss & target", "Use a precise percentage, points, R multiple, or another measurable rule."),
            ("5. Position size", "Specify the fixed quantity/lot size you want to test."),
            ("6. Risk limits", "Define daily loss, trade-count, position-value and trading-session limits."),
            ("7. Costs", "Account for brokerage, STT, exchange fees, GST and slippage when evaluating results."),
        ]
        for title, detail in checklist:
            st.markdown(f"**{title}** — {detail}")
        st.markdown("#### Make conditions measurable")
        st.caption("Use explicit price fields, indicators, previous-bar values, numbers, arithmetic, comparisons, "
                   "and logical operators. Avoid discretionary wording such as “I decide as it happens.”")
        st.markdown("#### Recommended workflow")
        st.caption("Idea → Strategy Builder → AI Strategy Agent (optional) → Backtest → Reality Check → "
                   "Practice/Paper Trading → Sandbox Rehearsal.")
        ui.page_link("pages/18_How_to_Build_a_Strategy.py",
                     label="📖 Open the full strategy-building guide", icon="📘")

    st.markdown("### 📈 Look at a real chart before writing a rule")
    st.caption(
        "Writing an entry rule without seeing real candles means guessing. Load a chart below to check things like "
        "whether the previous candle was up or down, or where RSI sits right now, before you describe a condition."
    )
    c1, c2, c3 = st.columns(3)
    sb_market = c1.selectbox("Market", list(MARKETS), key="sb_chart_market")
    sb_interval = c2.selectbox("Candle size", list(INTERVALS), index=2, key="sb_chart_interval")
    sb_load = c3.button("Load chart", key="sb_chart_load", width="stretch")

    if sb_load:
        try:
            ticker = MARKETS[sb_market]
            yf_interval, yf_period = INTERVALS[sb_interval]
            st.session_state["sb_chart_df"] = fetch_ohlc(ticker, yf_interval, yf_period)
            st.session_state["sb_chart_label"] = f"{sb_market} · {sb_interval}"
            st.session_state["sb_chart_ai"] = None
        except LiveDataError as exc:
            st.error(f"Couldn't load real data: {exc}. Showing practice data instead so you can still see the page work.")
            st.session_state["sb_chart_df"] = generate_sample_data(days=10, seed=1)
            st.session_state["sb_chart_label"] = f"{sb_market} · {sb_interval} (practice data, real data failed)"
            st.session_state["sb_chart_ai"] = None

    chart_df = st.session_state.get("sb_chart_df")
    if chart_df is not None:
        st.caption(st.session_state.get("sb_chart_label", ""))
        ui.show_chart(candlestick(chart_df, height=320, max_bars=150))
        facts = chart_facts(chart_df)
        lines = describe_chart_facts(facts)
        if lines:
            st.markdown("\n".join(f"- {line}" for line in lines))

        agent = StrategyAgent()
        if not agent.available:
            st.caption("Add an AI provider key to also get a suggested rule phrased from this chart. "
                       "The facts above are computed directly either way, no AI needed for those.")
        elif st.button("🤖 Suggest a rule from this chart", key="sb_chart_ai_btn"):
            result = agent.suggest_from_chart(facts)
            if result.ok:
                st.session_state["sb_chart_ai"] = result.data
            else:
                st.warning(result.message)

        ai = st.session_state.get("sb_chart_ai")
        if ai:
            st.info(ai["chart_read"])
            ac1, ac2 = st.columns(2)
            with ac1:
                st.markdown(f"**Suggested entry:** {ai['suggested_entry']}")
                if st.button("Use as entry level rule", key="sb_use_entry"):
                    st.session_state["sb_level"] = ai["suggested_entry"]
                    st.rerun()
            with ac2:
                st.markdown(f"**Suggested exit:** {ai['suggested_exit']}")
                if st.button("Use as confirmation rule", key="sb_use_confirmation"):
                    st.session_state["sb_confirmation"] = ai["suggested_exit"]
                    st.rerun()
            for caveat in ai.get("caveats", []):
                st.caption(f"⚠️ {caveat}")
            st.caption("An AI suggestion, not a backtested result — check it on the Backtest page before trusting it.")

    st.divider()

    with strategies_scope() as library:
        saved = library.list()
        repo_configs = []
        for f in sorted(glob.glob("configs/*.yaml")):
            try:
                with open(f, "r", encoding="utf-8") as yf:
                    c = yaml.safe_load(yf)
                if isinstance(c, dict) and "name" in c:
                    cap = c.get("capital", 10000)
                    repo_configs.append({
                        "id": f"file:{f}",
                        "name": f"Sample strategy: {c.get('name', 'Untitled')} (Rs {cap:,})",
                        "market": c.get("name", "config"),
                        "metrics": {"trades": "sample"},
                        "config": c,
                    })
            except Exception:
                pass
        all_strategies = saved + repo_configs
        st.markdown("### 🗂️ Strategies")
        st.caption(f"{len(saved)} saved by you in this session · {len(repo_configs)} built-in sample strategies. "
                   "Samples are examples to learn from, not recommendations.")
        st.metric("Strategies available", len(all_strategies))
        if all_strategies:
            selected = st.selectbox(
                "Choose a saved strategy",
                all_strategies,
                format_func=lambda item: f"{item['name']} · {item['market'] or 'Custom'} · "
                                         f"{item['metrics'].get('trades', 0)} trades",
                key="saved_strategy_picker",
            )
            if st.button("▶ Use selected strategy in Backtest", key="use_saved_strategy"):
                if selected["id"].startswith("file:"):
                    st.session_state["last_raw"] = selected["config"]
                    st.session_state["saved_backtest_cfg"] = selected["config"]
                    st.session_state["selected_saved_strategy"] = selected["id"]
                    ui.safe_switch_page("pages/05_Backtest.py")
                else:
                    record = library.get(selected["id"])
                    if record:
                        st.session_state["last_raw"] = record["config"]
                        st.session_state["saved_backtest_cfg"] = record["config"]
                        st.session_state["selected_saved_strategy"] = record["id"]
                        library.mark_used(record["id"])
                        ui.safe_switch_page("pages/05_Backtest.py")
        else:
            st.caption("No saved strategies yet. Run a backtest and use **Save strategy + results** to create your first one.")

    if st.button("Load supplied New Era Strategy 1.0 profile", key="load_new_era_profile"):
        st.session_state["strategy_rules"] = {
            "name": "New Era Strategy 1.0",
            "market": "NIFTY",
            "timeframe": "15m",
            "direction": "Long and short",
            "entry_level": "PE: formation state from EMA Smooth 9 < EMA 33 < HMA 27 < HMA 22 < HMA 18, RSI(5) > 65 and RSI SMA(5) > 60, CCI(14) > 100 and CCI SMA(5) > 80; then signal when close < captured low. CE: reverse indicator ordering, RSI(5) < 25 and RSI SMA(5) < 30, CCI(14) < -50 and CCI SMA(5) < -20; then signal when close > captured high.",
            "confirmation": "The supplied Pine Script uses a stateful formation candle range. It updates the captured high/low while the formation remains active, then requires the breakout candle to close beyond the captured boundary.",
            "stop_loss": "PE: min(previous-bar high, signal-bar high). CE: min(previous-bar low, signal-bar low). Optional SL Max Points % is 0 by default (disabled).",
            "take_profit": "Target ratio 2R by default, calculated from the signal-bar close and the signal-bar-derived stop distance.",
            "skip_trade": "Only formation/signal processing from 09:15 to before 15:00. The supplied script also squares off at the day-close window.",
            "position_sizing": "Pine strategy qty = 1.",
            "notes": "Source: supplied TradingView Pine Script 'New Era Strategy 1.0'. This profile records the source rules; it does not silently alter them. The deterministic backtester has a dedicated new_era_1_0 implementation.",
        }
        st.success("New Era Strategy 1.0 profile loaded. Review the captured rules before backtesting.")

    with st.form("strategy_builder"):
        name = st.text_input("Strategy name", placeholder="Example: Previous-week level reversal")
        timeframe = st.selectbox("Timeframe", ["5m", "15m", "30m", "1h", "Daily"], index=1)
        market = st.selectbox("Market", ["NIFTY", "BANKNIFTY", "Other"])
        side = st.selectbox("Direction", ["Long only", "Short only", "Long and short"])
        level = st.text_area(
            "Entry level rule",
            placeholder="Example: price touches previous week's high or low.",
            height=90,
            key="sb_level",
        )
        confirmation = st.text_area(
            "Confirmation rule",
            placeholder="Example: 15-minute candle closes back inside the level AND volume is above its 20-bar average.",
            height=100,
            key="sb_confirmation",
        )
        stop = st.text_input("Stop-loss rule", placeholder="Example: 30 Nifty points beyond the level.")
        target = st.text_input(
            "Take-profit rule",
            placeholder="Use a precise rule, not 'I decide as it happens'. Example: 1.5R or opposite level.",
        )
        skip = st.text_area(
            "Skip-trade rule",
            placeholder="Example: skip during scheduled major news and outside 09:30–11:00 / 13:00–15:15.",
            height=80,
        )
        sizing = st.text_input("Position-sizing rule", placeholder="Example: 1 lot while testing.")
        notes = st.text_area("Notes / unresolved questions", height=80)
        submitted = st.form_submit_button("Save rule set")

    if submitted:
        if not name.strip() or not level.strip() or not confirmation.strip() or not stop.strip() or not target.strip():
            st.error("Name, entry level, confirmation, stop-loss and take-profit are required.")
        else:
            rules = {
                "name": name.strip(),
                "market": market,
                "timeframe": timeframe,
                "direction": side,
                "entry_level": level.strip(),
                "confirmation": confirmation.strip(),
                "stop_loss": stop.strip(),
                "take_profit": target.strip(),
                "skip_trade": skip.strip(),
                "position_sizing": sizing.strip(),
                "notes": notes.strip(),
            }
            st.session_state["strategy_rules"] = rules
            st.success("Rule set captured. Review it below before using it in a backtest.")

    rules = st.session_state.get("strategy_rules")
    if rules:
        st.divider()
        st.markdown("### Current rule set")
        st.json(rules)
        st.download_button(
            "Download strategy JSON",
            json.dumps(rules, indent=2),
            file_name="strategy_rules.json",
            mime="application/json",
        )
        try:
            ui.page_link("pages/20_AI_Strategy_Agent.py", label="Next: AI Strategy Agent", icon="🤖")
        except Exception:
            pass

st.divider()
ui.check_row("PASS", "No broker connection", "The builder only records deterministic rules.")
ui.check_row("PASS", "No live orders", "Saving or downloading a strategy cannot place an order.")
ui.check_row("WARN", "Discretionary exits are not testable as written",
             "Convert 'I decide as it happens' into a measurable rule.")
ui.workflow_nav("strategy", complete=st.session_state.get("strategy_rules") is not None)
ui.footer_note()
