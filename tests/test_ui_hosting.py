import pathlib
import datetime as dt
import os

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from algobot import ui  # noqa: E402
from algobot.charts import candlestick, equity_drawdown, payoff_chart, pnl_bars, premium_line  # noqa: E402
from algobot.feedback import FeedbackError, FeedbackStore  # noqa: E402
from algobot.journal import Journal, JournalError, journal_rows_from_csv, journal_to_csv  # noqa: E402
from algobot.options import breakeven_analysis, payoff_curve  # noqa: E402
from algobot.practice import PracticeSession, PracticeSettings  # noqa: E402
from algobot.worlds import generate_world  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def app(name, **state):
    path = os.path.join(ROOT, name)
    at = AppTest.from_file(path, default_timeout=60)
    for key, value in state.items():
        at.session_state[key] = value
    return at


# ------------------------------------------------------------------ charts
def test_candlestick_handles_normal_empty_and_tiny_inputs():
    df = generate_world("trend", 3, 2, 24500.0)
    assert candlestick(df) is not None
    assert candlestick(df.iloc[:0]) is None
    assert candlestick(df.iloc[:1]) is not None
    assert candlestick(df, volume=False) is not None


def test_candlestick_draws_trade_markers_only_for_bars_on_screen():
    df = generate_world("noise", 3, 2, 1000.0)
    trades = pd.DataFrame([
        {"entry_time": df.index[10], "exit_time": df.index[20], "side": "LONG", "entry_price": 1000.0, "exit_price": 1005.0, "net_pnl": 40.0},
        {"entry_time": df.index[50], "exit_time": pd.NaT, "side": "SHORT", "entry_price": 1001.0, "exit_price": np.nan, "net_pnl": 0.0},
    ])
    chart = candlestick(df, trades=trades, hlines={"day open": 1000.0, "junk": float("nan")}, max_bars=400)
    text = str(chart.to_dict())
    assert "triangle-up" in text and "triangle-down" in text and "day open" in text and "junk" not in text
    # Trades outside the visible window are quietly left out instead of crashing.
    hidden = candlestick(df, trades=trades, max_bars=5)
    assert hidden is not None and "triangle" not in str(hidden.to_dict())


def test_other_charts_build_and_refuse_to_draw_nothing():
    series = pd.Series(np.linspace(100, 110, 30), index=pd.date_range("2025-01-06 09:15", periods=30, freq="5min"))
    assert equity_drawdown(series) is not None and equity_drawdown(series.iloc[:1]) is None
    assert pnl_bars(pd.Series([50.0, -20.0], index=["a", "b"])) is not None and pnl_bars(pd.Series(dtype=float)) is None
    assert premium_line(series, entry=101, stop=99) is not None and premium_line(series.iloc[:1]) is None
    curve = payoff_curve(24500, 24500, 3, 14, "CE", 1, 65)
    assert payoff_chart(curve, 45.0) is not None and payoff_chart(curve.iloc[:1]) is None


def test_payoff_curve_crosses_zero_at_the_breakeven_move():
    kw = dict(spot=24500, strike=24500, days_to_expiry=3, iv_pct=14, kind="CE", holding_days=1, lot_size=65)
    for extra in (dict(), dict(entry_premium=140.0, spread_per_unit=1.0, charges_round_trip=100.0),
                  dict(spread_per_unit=0.6, charges_round_trip=100.0, iv_change_pct=-2)):
        curve = payoff_curve(**kw, **extra)
        be = breakeven_analysis(**kw, **extra)["breakeven_points"]
        assert abs(float(np.interp(be, curve["move"], curve["pnl_per_lot"]))) < 5.0      # rupees per lot, interpolation error
        assert curve["pnl_per_lot"].is_monotonic_increasing                                 # a call: up is better
    puts = payoff_curve(**{**kw, "kind": "PE"})
    assert puts["pnl_per_lot"].is_monotonic_decreasing                                      # a put: down is better
    with pytest.raises(ValueError):
        payoff_curve(**kw, points=2)


# ------------------------------------------------------------------ ui helpers
def test_number_helpers():
    assert ui.inr(1234.4) == "₹1,234" and ui.inr(-500) == "-₹500" and ui.inr(720, sign=True) == "+₹720"
    assert ui.tone(5) == "up" and ui.tone(-5) == "down" and ui.tone(0) == ""


def test_html_helpers_escape_what_they_are_given():
    assert "<script>" not in ui.pill("<script>alert(1)</script>")
    assert "&lt;script&gt;" in ui.card("<b>x</b>", "<script>alert(1)</script>")


# ------------------------------------------------------------------ practice markers need the spot levels
def test_practice_records_carry_the_index_level_at_entry_and_exit():
    bars = generate_world("trend", 3, 4, 24500.0)
    s = PracticeSession(bars, PracticeSettings(capital=100000.0), start_index=20)
    entry_spot = s.spot
    s.buy("CE", s.atm_strike(), 1)
    s.advance(10)
    exit_spot = s.spot
    rec = s.close()
    assert rec["entry_spot"] == pytest.approx(entry_spot) and rec["exit_spot"] == pytest.approx(exit_spot)


# ------------------------------------------------------------------ journal backup
def test_journal_csv_round_trip_keeps_everything_including_awkward_text():
    j = Journal()
    a = j.add_trade("NIFTY 24500 CE", "BUY", 65, 100, opened_at="2026-09-21 10:00", stop_price=85, target_price=130,
                    setup="breakout", notes='says "hi", then\nnew line')
    j.close_trade(a, 112, closed_at="2026-09-21 12:00", charges=60, lessons="waited for the close")
    j.add_trade("NIFTY 24400 PE", "BUY", 65, 90, opened_at="2026-09-21 14:00")             # still open
    k = Journal()
    assert k.import_rows(journal_rows_from_csv(journal_to_csv(j))) == 2
    first, second = k.all_trades()
    assert first.net_pnl == pytest.approx(720) and first.stop_price == 85 and first.target_price == 130
    assert first.notes == 'says "hi", then\nnew line' and first.lessons == "waited for the close"
    assert second.exit_price is None and second.stop_price is None


def test_bad_journal_files_are_refused_with_a_reason():
    with pytest.raises(JournalError, match="missing columns"):
        journal_rows_from_csv("a,b\n1,2\n")
    with pytest.raises(JournalError):
        Journal().import_rows([{"instrument": "X", "side": "HOLD", "qty": 1, "entry_price": 1, "opened_at": "2026-09-21 10:00"}])


# ------------------------------------------------------------------ feedback
def test_feedback_is_saved_shared_and_defused_for_spreadsheets(tmp_path):
    path = str(tmp_path / "f.csv")
    store = FeedbackStore(path)
    store.add("Bhai", "Practice room", "A feature is missing", "Must have", "Show open interest", "=HYPERLINK(\"x\")")
    store.add("", "Test lab", "Other", "Nice to have", "Nicer colours")
    text = store.to_text()
    assert text.index("Must have") < text.index("Nice to have") and "Show open interest" in text
    assert "'=HYPERLINK" in store.to_csv() and "'=HYPERLINK" in open(path, encoding="utf-8").read()   # no live formula
    assert len(FeedbackStore(path).items) == 2                                                          # survives a restart
    with pytest.raises(FeedbackError):
        store.add("x", "Test lab", "Other", "Nice to have", "   ")
    with pytest.raises(FeedbackError):
        store.add("x", "Test lab", "Other", "Nice to have", "y" * 3001)


def test_feedback_page_saves_and_offers_the_text_to_send(tmp_path, monkeypatch):
    monkeypatch.setenv("ALGOBOT_FEEDBACK", str(tmp_path / "fb.csv"))
    at = app("pages/08_Feedback.py")
    at.run()
    assert not at.exception
    at.text_area(key="fb_message").set_value("The option chain needs open interest.")
    at.button(key="fb_submit").click().run()
    assert not at.exception and any("Saved" in s.value for s in at.success)
    assert "open interest" in at.text_area(key="fb_share").value
    assert (tmp_path / "fb.csv").exists()
    at.text_area(key="fb_message").set_value("   ")
    at.button(key="fb_submit").click().run()
    assert any("Please write" in e.value for e in at.error)


# ------------------------------------------------------------------ front page
def test_front_page_loads_with_links_and_the_safety_strip(monkeypatch):
    # Trading_Desk.py (now "Market Desk") calls st.stop() right after its safety
    # strip when no Upstox token is configured, before reaching the Data Integrity
    # section this test also checks. A dummy token lets it past that gate; the real
    # hub it starts never reaches the network in this sandboxed test environment,
    # same as pages/22_Live_Markets.py and Trading_Desk.py already do under AppTest
    # elsewhere in this suite.
    import algobot.live_market as live_market
    monkeypatch.setattr(live_market, "market_data_token", lambda: "fake-token-not-a-real-secret")
    at = app("Trading_Desk.py")
    at.run()
    assert not at.exception
    strip = " ".join(m.value for m in at.markdown)
    assert "Live orders" in strip and "OFF" in strip and "NO LIVE ORDERS" in strip
    # Trading_Desk.py is now the Market Desk (commit 85b6ffd "Replace Trading Desk
    # chart with Upstox V3 Market Desk") -- it no longer carries its own copy of the
    # old "never do / Place an order" wording, but still states plainly that this
    # page only visualizes data and never places a real order.
    assert "No live orders" in strip
    assert "only visualizes data" in strip


def test_the_old_entry_point_still_starts_the_same_page():
    at = app("dashboard.py")
    at.run()
    # Trading_Desk.py's own title changed to "Market Desk" (commit 85b6ffd); this
    # test only cares that the old `streamlit run dashboard.py` entry point still
    # redirects into it and renders real content, under whatever its current title is.
    assert not at.exception and any("Market Desk" in m.value for m in at.markdown)


def test_every_page_in_the_menu_loads_with_no_exception():
    pages = [p for p in sorted(os.listdir(os.path.join(ROOT, "pages"))) if p.endswith(".py")]
    assert len(pages) >= 8
    for name in pages:
        at = app(os.path.join("pages", name))
        at.run()
        assert not at.exception, name


# ------------------------------------------------------------------ password screen and hosted mode
def test_password_screen_blocks_every_page_until_the_right_password(monkeypatch):
    monkeypatch.setenv("ALGOBOT_PASSWORD", "open-sesame")
    at = app("pages/01_Position_size.py")
    at.run()
    assert not at.exception
    assert not list(at.metric)                                                      # the page content is not shown
    # "Private trading desk" was the pre-rebrand login copy; the branded
    # TradeALGO login (commit 56ef10d) replaced it with this sign-in heading.
    assert any("Sign in to continue to your TradeALGO workspace" in m.value for m in at.markdown)
    at.text_input(key="ab_pw").set_value("wrong")
    at.button(key="ab_login_btn").click().run()
    assert any("not correct" in e.value for e in at.error) and not list(at.metric)
    at.text_input(key="ab_pw").set_value("open-sesame")
    at.button(key="ab_login_btn").click().run()
    assert not at.exception and [m.label for m in at.metric][0] == "Lots allowed"


def test_too_many_wrong_passwords_lock_the_session(monkeypatch):
    monkeypatch.setenv("ALGOBOT_PASSWORD", "open-sesame")
    monkeypatch.setattr("time.sleep", lambda s: None)
    at = app("pages/01_Position_size.py")
    at.run()
    for _ in range(5):
        at.text_input(key="ab_pw").set_value("nope")
        at.button(key="ab_login_btn").click().run()
    at.run()
    assert any("Too many incorrect attempts" in e.value for e in at.error)
    assert not [w for w in at.text_input if w.key == "ab_pw"]                       # the box is gone


def test_hosted_mode_keeps_each_visitors_journal_in_memory_only(tmp_path, monkeypatch):
    monkeypatch.setenv("ALGOBOT_HOSTED", "1")
    monkeypatch.setenv("ALGOBOT_JOURNAL", str(tmp_path / "journal.db"))
    at = app("pages/02_Journal_and_report.py")
    at.run()
    assert not at.exception
    at.text_input(key="j_instrument").set_value("NIFTY 24500 CE")
    at.number_input(key="j_entry").set_value(100.0)
    at.number_input(key="j_stop").set_value(85.0)
    at.text_input(key="j_opened").set_value("2026-09-21 10:00")
    at.button(key="j_add").click().run()
    assert not at.exception and any("Trade #1 recorded" in s.value for s in at.success)
    at.button(key="j_add").click().run()                                            # rerun in the same session
    assert not at.exception and at.session_state["_ab_journal"].all_trades()[0].instrument == "NIFTY 24500 CE"
    assert not (tmp_path / "journal.db").exists()                                   # nothing written to a shared file
    assert any("HOSTED" in m.value for m in at.markdown)
    # a different visitor (a new session) does not see it
    other = app("pages/02_Journal_and_report.py")
    other.run()
    assert other.session_state["_ab_journal"].all_trades() == []


def test_local_mode_still_saves_to_the_journal_file(tmp_path, monkeypatch):
    monkeypatch.setenv("ALGOBOT_JOURNAL", str(tmp_path / "journal.db"))
    at = app("pages/02_Journal_and_report.py")
    at.run()
    at.text_input(key="j_instrument").set_value("NIFTY 24500 CE")
    at.number_input(key="j_entry").set_value(100.0)
    at.text_input(key="j_opened").set_value("2026-09-21 10:00")
    at.button(key="j_add").click().run()
    assert (tmp_path / "journal.db").exists() and len(Journal(str(tmp_path / "journal.db")).all_trades()) == 1
    assert any("LOCAL" in m.value for m in at.markdown)


def test_launchers_and_the_start_here_guide_ship_with_the_project():
    for name in ("run_windows.bat", "run_mac.command", "START_HERE.txt", ".streamlit/config.toml", "HOSTING.md"):
        assert os.path.exists(os.path.join(ROOT, name)), name
    bat = open(os.path.join(ROOT, "run_windows.bat"), encoding="utf-8").read()
    assert "Trading_Desk.py" in bat and "requirements.txt" in bat


# ------------------------------------------------- one UI on every page
def test_every_page_uses_shared_setup_and_header():
    """No page may fall back to the old UI: all 27 use ui.setup + ui.header."""
    import glob
    pages = sorted(glob.glob(os.path.join(ROOT, "pages", "*.py")))
    assert len(pages) == 27
    for path in pages:
        src = open(path, encoding="utf-8").read()
        assert "ui.setup(" in src, path
        assert "ui.header(" in src, path


def test_sidebar_toggle_is_never_hidden():
    """stHeader holds the collapsed-sidebar toggle; hiding it strands phones."""
    desk = open(os.path.join(ROOT, "Trading_Desk.py"), encoding="utf-8").read()
    assert "☰ Menu" not in desk  # menu button removed; sidebar is the only nav
    assert '[data-testid="stSidebarCollapsedControl"]' in ui.CSS
    assert "orientation:landscape" in ui.CSS
    for src in (ui.CSS, desk):
        assert 'header[data-testid="stHeader"], [data-testid="stToolbar"] {\n  display: none' not in src


def test_every_ui_call_exists_in_ui_module():
    """Guard against live AttributeError crashes (19 Dec 2026 menu_button).

    Every ui.<name> attribute used by Trading_Desk.py or any page must be
    defined in algobot/ui.py. AST-based, so strings/comments don't count.
    """
    import ast
    import glob

    ui_src = open(os.path.join(ROOT, "algobot", "ui.py"), encoding="utf-8").read()
    defined = set()
    for node in ast.parse(ui_src).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defined.add(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    defined.add(target.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            defined.add(node.target.id)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                defined.add(alias.asname or alias.name.split(".")[0])

    assert "menu_button" in defined
    assert callable(getattr(ui, "menu_button", None))

    sources = [os.path.join(ROOT, "Trading_Desk.py")]
    sources += sorted(glob.glob(os.path.join(ROOT, "pages", "*.py")))
    missing = {}
    for path in sources:
        tree = ast.parse(open(path, encoding="utf-8").read())
        for node in ast.walk(tree):
            if (isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id == "ui"
                    and node.attr not in defined):
                missing.setdefault(os.path.basename(path), set()).add(node.attr)
    assert not missing, f"ui.* attributes missing from algobot/ui.py: {missing}"


def test_desk_label_does_not_depend_on_cached_modules():
    """19 Dec 2026: Streamlit Cloud ran the new desk script against cached
    algobot.live_data and Saturday data read LIVE. The desk must gate its
    LIVE label inline. (The ☰ Menu was removed later that day; navigation
    is the sidebar only.)"""
    import ast

    import pandas as pd

    desk = open(os.path.join(ROOT, "Trading_Desk.py"), encoding="utf-8").read()
    assert "☰ Menu" not in desk and "_desk_menu" not in desk
    assert "ui.menu_button" not in desk
    assert "def _label_is_really_live" in desk
    assert "def _trim_post_close_bars" in desk
    assert "LAST SESSION · market closed" in desk
    assert "_label_is_really_live(latest.get" in desk  # price override gated inline

    # Exercise the inline gate itself, extracted from the desk source.
    tree = ast.parse(desk)
    fn = next(n for n in tree.body
              if isinstance(n, ast.FunctionDef) and n.name == "_label_is_really_live")
    ns = {"pd": pd}
    exec(compile(ast.Module(body=[fn], type_ignores=[]), "Trading_Desk.py", "exec"), ns)
    gate = ns["_label_is_really_live"]
    # Saturday, Friday tick -> never LIVE
    assert gate(pd.Timestamp("2026-12-18 15:29"),
                now=pd.Timestamp("2026-12-19 12:00")) is False
    # Friday in-session, fresh tick -> LIVE allowed
    assert gate(pd.Timestamp("2026-12-18 11:00"),
                now=pd.Timestamp("2026-12-18 11:03")) is True
    # Friday in-session, stale tick -> not LIVE
    assert gate(pd.Timestamp("2026-12-18 11:00"),
                now=pd.Timestamp("2026-12-18 11:20")) is False
    # After close same day -> not LIVE; before open -> not LIVE
    assert gate(pd.Timestamp("2026-12-18 15:29"),
                now=pd.Timestamp("2026-12-18 15:35")) is False
    assert gate(pd.Timestamp("2026-12-18 09:14"),
                now=pd.Timestamp("2026-12-18 09:14")) is False


def test_canva_design_layer_applied():
    """Canva final design: palette, white cards, stack, pill, auto-close."""
    from algobot import ui
    css = ui.CANVA_CSS
    for token in ("#172033", "#2563EB", "#20D9A0", "#FFFFFF"):
        assert token in css
    assert "radial-gradient" not in css  # blue blob gone
    assert "@media (max-width:700px)" in css
    assert "flex-direction:column" in css  # phone columns stack
    assert ".ab-pill" in css and "border-radius:999px" in css
    assert ".ta-drawer-title" in css  # drawer heading styled, no overlap
    assert "padding:.75rem 1rem 7.5rem" in css  # bottom safe area
    src = pathlib.Path(ui.__file__).read_text(encoding="utf-8")
    assert "st.markdown(CANVA_CSS" in src
    assert "☰ Menu" not in src.split("def header(")[1].split("def ticker")[0]

def test_compact_one_row_header():
    """Header: brand left, theme right, no menu button (sidebar nav)."""
    from algobot import ui
    src = pathlib.Path(ui.__file__).read_text(encoding="utf-8")
    header_src = src.split("def header(")[1].split("def ticker")[0]
    assert 'label="⌂ Home"' not in header_src
    assert 'label="👤 Profile"' not in header_src
    assert "☰ Menu" not in header_src
    assert "min-height:56px" in ui.CANVA_CSS
    assert "flex-wrap:nowrap" in ui.CANVA_CSS


def test_sidebar_links_never_break_letter_by_letter():
    """Laptop screenshot: sidebar labels broke vertically letter-by-letter."""
    from algobot import ui
    css = ui.CANVA_CSS
    assert "min-width:260px" in css  # desktop sidebar pinned readable width
    assert "word-break:normal" in css
    assert "overflow-wrap:normal" in css
    assert "flex-wrap:nowrap" in css  # icon+label one row
    assert "padding:12px 14px" in css  # compact cards, no cavernous space


def test_glass_ui_layer_applied():
    """Glassmorphism: gradient mesh, translucent blur panes, light border."""
    from algobot import ui
    css = ui.GLASS_CSS
    assert "backdrop-filter:blur(14px)" in css
    assert "rgba(124,58,237" in css  # purple mesh
    assert "rgba(20,184,166" in css  # teal mesh
    assert "border:1px solid var(--glass-line)" in css
    assert "@media (max-width:700px)" in css  # lighter blur on phone
    src = pathlib.Path(ui.__file__).read_text(encoding="utf-8")
    assert "st.markdown(GLASS_CSS" in src


def test_card_polish_and_contrast():
    """Step cards: no tall empty boxes; dark/white text contrast; menu clear."""
    from algobot import ui
    css = ui.CANVA_CSS
    # Cards hug their content, balanced padding, consistent gaps.
    assert "min-height:0 !important" in css
    assert "padding:14px 16px" in css
    assert "gap:14px" in css
    assert "justify-content:center" in css  # content vertically balanced
    assert "stVerticalBlockBorderWrapper" in css  # bordered step/info cards
    # White card = dark text; caption on white is dark slate, not pale grey.
    assert ".ab-card p" in css and "color:#334155" in css
    assert "color:#475569" in css
    # Dark sidebar keeps light text.
    assert '[data-testid="stSidebar"] p' in css and "#D7E1EF" in css
    assert "background:#2563EB" in css and "color:#FFFFFF" in css


def test_desk_hero_contrast():
    """Glass hero must not force dark text onto the HUD / secondary button."""
    src = pathlib.Path("Trading_Desk.py").read_text(encoding="utf-8")
    assert ".ta-hero *,.ta-card *" not in src  # blanket override removed
    assert ".ta-hero .ta-hud-card{background:rgba(7,11,24,.55)" in src
    assert ".ta-hero .ta-hud-row b{color:#FFFFFF" in src
    assert ".ta-hero .ta-btn.secondary{background:rgba(255,255,255,.10)" in src


def test_glass_covers_every_card_and_contrast():
    """No solid-white cards left; drawer/expander/toggle readable on glass."""
    from algobot import ui
    css = ui.GLASS_CSS
    # Every white-card selector from the layer below is also glass.
    for sel in (".ab-card", "stVerticalBlockBorderWrapper", ".ab-check",
                ".ab-strip", ".profile-hero", ".profile-section",
                ".ta-vision-result-card", "stMetric", "stExpander", "stForm"):
        assert sel in css, sel
    assert ".ab-card *,.ab-check" not in css  # sanity: real selector list below
    assert ".ab-card *," in css and ".ab-check *,.ab-strip *" in css
    # Reference style: dark navy translucent, never white cards.
    assert "rgba(23,32,51,.72)" in css and "rgba(11,18,38,.62)" in css
    assert ".ta-back-to-top{display:none" in css  # floating button removed
    src_ui = pathlib.Path(ui.__file__).read_text(encoding="utf-8")
    assert 'class="ta-back-to-top" href' not in src_ui  # never rendered
    assert "def menu_button" in src_ui  # no-op API kept for cached modules
    # Expander summary/details transparent glass, light chevron.
    assert "stExpanderDetails" in css
    assert '[data-testid="stExpander"] summary svg' in css
    # Collapsed-sidebar toggle visible glass at every width.
    assert '[data-testid="stSidebarCollapsedControl"]' in css
    assert "z-index:100004" in css
    # Desk final block (rendered last) is glass, not white repaint.
    src = pathlib.Path("Trading_Desk.py").read_text(encoding="utf-8")
    assert ".ta-hero,.ta-card,.ta-panel,[class*=\"ta-kpi\"]{background:#FFFFFF" not in src
    assert "Glass final override" in src
    assert "backdrop-filter:blur(14px)" in src


def test_glass_final_fix_no_menu_no_backtotop_sidebar_expander():
    """19 Dec live verify after PR #31: stale Menu/back-to-top still showed,
    desktop sidebar missing, expander labels dark-on-dark."""
    from algobot import ui
    src_ui = pathlib.Path(ui.__file__).read_text(encoding="utf-8")
    css = ui.GLASS_CSS
    # Nothing renders them, and no CSS layer may paint them visible again.
    assert 'st.button("☰ Menu"' not in src_ui
    assert 'class="ta-back-to-top" href' not in src_ui
    assert ".ta-back-to-top {\n    position: fixed !important;\n    right: 24px !important;\n    bottom: 24px !important;\n    z-index: 99999 !important;\n    display: none !important;" in src_ui
    # Stale cached-module copies hidden by widget key + class + container.
    for sel in (".st-key-top_menu", ".st-key-desk_menu_button",
                ".st-key-desk_top_menu", ".st-key-top_menu_drawer",
                ".st-key-desk_menu_drawer", ".st-key-mobile_menu_drawer",
                '[data-testid="stElementContainer"]:has(.ta-back-to-top)'):
        assert sel in css, sel
    assert "visibility:hidden !important;pointer-events:none !important" in css
    # Sidebar opens on load (auto kept a persisted collapsed state) and the
    # toggle is visible/tappable; header no longer height-clips it.
    assert 'initial_sidebar_state="expanded"' in src_ui
    assert 'header[data-testid="stHeader"]{height:2.75rem' in css
    assert '[data-testid="stSidebarCollapseButton"]' in css
    assert "z-index:100005" in css
    # Expander label light on dark glass, every wrapper Streamlit may use.
    assert '[data-testid="stExpander"] summary *' in css
    assert '[data-testid="stExpander"] details>summary' in css
    assert "color:#F2F6FF !important;fill:#F2F6FF !important" in css
    # Desk CSS renders last; it must carry the same hides/labels.
    desk = pathlib.Path("Trading_Desk.py").read_text(encoding="utf-8")
    assert ".st-key-desk_menu_button" in desk
    assert ':has(.ta-back-to-top)' in desk
    assert '[data-testid="stExpander"] summary *' in desk


def test_sidebar_collapse_expand_toggle_all_widths():
    """19 Dec live desktop 1920: sidebar off-screen, toggle invisible.

    Streamlit >=1.48 renamed the toggle to stExpandSidebarButton (old
    collapsedControl selectors are dead). The sidebar must open at
    260px on desktop, close with its collapse button, and reopen from
    the small fixed glass expand toggle; phone uses the drawer. Same
    rules in ui.GLASS_CSS and in the desk block that renders last.
    """
    from algobot import ui
    desk = pathlib.Path("Trading_Desk.py").read_text(encoding="utf-8")
    for css in (ui.GLASS_CSS, desk):
        assert '[data-testid="stExpandSidebarButton"]' in css
        assert "Sidebar visible final" in css
        # Desktop open state: 260px, in flow.
        assert '[data-testid="stSidebar"][aria-expanded="true"]' in css
        assert "transform:none !important;margin-left:0 !important" in css
        assert "flex:0 0 260px !important" in css
        # Desktop closed state: slid out, expand toggle shown again.
        assert "Sidebar collapse + top space final" in css
        assert '[data-testid="stSidebar"][aria-expanded="false"]' in css
        assert "margin-left:-260px !important" in css
        assert '[data-testid="stSidebarCollapseButton"]{display:flex' in css
        # Phone drawer open state + 44px glass toggle.
        assert '[data-testid="stSidebar"][aria-expanded="true"]' in css
        assert "width:min(86vw,320px) !important" in css
        assert "z-index:100006 !important" in css
    # No layer may height-clip the header that holds the toggle.
    assert 'header[data-testid="stHeader"] {\n    height: 0' not in ui.CSS
    assert "height:0 !important; min-height:0" not in ui.CSS


def test_logo_is_inline_svg_and_sidebar_brand_compact():
    """19 Dec screenshots: header showed a broken logo image with clipped
    alt text ("TradeALGO / Trading Desk"); sidebar tagline wrapped to two
    lines and the Guest pill overflowed the brand card. The logo is now
    inline SVG everywhere (header, sidebar, login) so it always renders,
    the brand name appears once, and the sidebar brand card is compact.
    """
    src = pathlib.Path("algobot/ui.py").read_text(encoding="utf-8")
    app = pathlib.Path("algobot/appstate.py").read_text(encoding="utf-8")
    assert 'class="ta-logo-svg"' in ui._LOGO_SVG
    header_src = src.split("def header(")[1].split("def ticker")[0]
    assert "<img" not in header_src
    assert header_src.count("Trade<span>ALGO</span>") == 1  # name once
    assert "data:image/webp" not in src
    assert "Market Desk Logo" not in src
    assert "<img" not in app and "base64" not in app
    css = ui.GLASS_CSS
    # Tagline one small line; Guest pill fits inside the brand card.
    assert ".ta-sidebar-tag{margin:5px 0 0 41px" in css
    assert "font-size:.58rem !important;letter-spacing:.13em" in css
    assert ".ab-menu-head .ta-guest-label" in css
    assert "max-width:calc(100% - 41px)" in css
    assert ".ab-menu-head{padding:10px 12px" in css


def test_sidebar_menu_no_overlap_readable_fonts():
    """19 Dec: sidebar cards overlapped while scrolling (sticky brand
    card), fonts were too small, and the Guest pill clipped at the
    right edge ("Guest · Paper accoun"). Final layer: brand card in
    normal flow, links 16px, group headings 13px, pill fully inside."""
    from algobot import ui
    css = ui.GLASS_CSS
    assert "Sidebar menu final" in css
    # No sticky brand card for nav rows to slide underneath.
    assert ".ab-menu-head{position:static !important" in css
    # Readable scale: links / headings / tagline / pill / caption.
    assert '[data-testid="stSidebar"] [data-testid="stPageLink"] a p{' in css
    assert "font-size:16px !important;line-height:1.35" in css
    assert ".ab-menu-section{display:flex !important" in css
    assert "font-size:13px !important;font-weight:800" in css
    assert "font-size:11px !important" in css  # tagline
    # Guest pill fully fits: no indent, no ellipsis clipping.
    assert "margin:11px 0 0 !important;padding:5px 12px" in css
    assert "font-size:13px !important" in css
    assert "overflow:visible !important;text-overflow:clip" in css
    # Clean scroll + consistent row spacing, active link highlighted.
    assert "overflow-y:auto !important;overflow-x:hidden" in css
    assert "min-height:46px !important;padding:10px 12px" in css
    assert 'a[aria-current="page"] p{color:#FFFFFF' in css


def test_advanced_sidebar_plain_section_no_nested_card():
    """19 Dec screenshot: Advanced expander nested a second card inside the
    sidebar; "Agent Simulation Lab" / "Swarm Simulation Lab" clipped at the
    right edge with dead space and double borders. Advanced is now a plain
    section like every other group, link text wraps instead of clipping,
    and any sidebar expander is flattened to one surface."""
    from algobot import ui
    src = open("algobot/ui.py", encoding="utf-8").read()
    assert '("Advanced", [' in src
    assert 'st.expander("Advanced"' not in src
    for label in ("Agent Simulation Lab", "Swarm Simulation Lab",
                  "Tick Engine", "OpenAlgo Execution", "Live Trading (locked)"):
        assert label in src
    css = ui.GLASS_CSS
    assert "Advanced sidebar final" in css
    assert "white-space:normal !important;overflow:visible !important" in css
    assert "overflow-wrap:break-word !important" in css
    assert '[data-testid="stSidebar"] [data-testid="stExpander"]{' in css
    assert "border:0 !important;background:transparent !important" in css


def test_sidebar_top_space_brand_at_top_and_all_pages_linked():
    """19 Dec screenshot: huge empty space above the sidebar brand card,
    and the sidebar could not close on desktop. Brand sits at the top
    (native header/content top padding removed) and every page in
    pages/ plus the Trading Desk is linked from the sidebar menu."""
    from algobot import ui
    desk = pathlib.Path("Trading_Desk.py").read_text(encoding="utf-8")
    for css in (ui.GLASS_CSS, desk):
        assert '[data-testid="stSidebarHeader"]{min-height:0' in css
        assert '[data-testid="stSidebarContent"]{padding-top:0' in css
        assert "padding:8px 14px 28px !important;margin-top:0" in css
        assert ".ab-menu-head{margin-top:0 !important}" in css
    src = pathlib.Path("algobot/ui.py").read_text(encoding="utf-8")
    menu_src = src.split("def _menu()")[1].split("def is_hinglish")[0]
    assert '"dashboard.py"' in menu_src  # Trading Desk home
    for page in sorted(pathlib.Path("pages").glob("*.py")):
        assert f"pages/{page.name}" in menu_src, page.name
    for label in ("My Profile", "Feedback", "Paper Trading", "Live Markets"):
        assert label in menu_src


def test_profile_page_dark_glass_stats():
    """Profile page: dark glass hero/stat cards like every other page,
    paper profit + strategies for owner and guest, no solid card and
    no decorative circle over the text."""
    src = pathlib.Path("pages/21_Profile.py").read_text(encoding="utf-8")
    assert "rgba(23,32,51,.72)" in src and "rgba(11,18,38,.62)" in src
    assert "backdrop-filter:blur(14px)" in src
    assert ".profile-hero:after" not in src
    assert "background:#111923" not in src
    for label in ("Total paper profit / loss", "Your paper profit / loss",
                  "Total strategies", "Your saved strategies",
                  "Owner account", "Guest · Paper account"):
        assert label in src, label


def test_collapse_button_always_visible_top_right():
    """19 Dec live: collapse button invisible even on hover (Streamlit's
    native control is hover-only opacity 0). It must be pinned as a 40px
    glass button at the sidebar top-right whenever the sidebar is open,
    hidden when closed, with the expand toggle fixed top-left. Same
    rules in ui.GLASS_CSS and in the desk block that renders last."""
    from algobot import ui
    desk = pathlib.Path("Trading_Desk.py").read_text(encoding="utf-8")
    for css in (ui.GLASS_CSS, desk):
        assert "Collapse button always visible final" in css
        assert ('[data-testid="stSidebar"][aria-expanded="true"] '
                '[data-testid="stSidebarCollapseButton"]{') in css
        assert "position:fixed !important;top:8px !important;left:208px" in css
        assert "width:40px !important;height:40px" in css
        assert "opacity:1 !important" in css
        assert ('[data-testid="stSidebar"][aria-expanded="false"] '
                '[data-testid="stSidebarCollapseButton"]{') in css
        assert "left:calc(min(86vw,320px) - 52px)" in css
        # Expand toggle fixed top-left when collapsed.
        assert '[data-testid="stExpandSidebarButton"]' in css
        assert "top:8px !important;left:8px !important" in css


def test_radio_checkbox_options_are_glass_cards():
    """19 Dec screenshot: Backtest strategy radio list was a confusing
    text wall -- no card separation, selected option hard to spot.
    Every radio/checkbox option is now its own glass card (bold 16px
    title, lighter 14px description, gap, hover, blue border + glow
    when selected), shared by all pages via ui.GLASS_CSS and mirrored
    in the desk's final block which renders last there."""
    from algobot import ui
    desk = pathlib.Path("Trading_Desk.py").read_text(encoding="utf-8")
    for css in (ui.GLASS_CSS, desk):
        assert "Radio/checkbox option cards final" in css
        assert '[data-testid="stRadio"] div[role="radiogroup"]{' in css
        assert "flex-direction:column !important;gap:12px" in css
        assert 'label[data-baseweb="radio"]' in css
        assert 'label[data-baseweb="checkbox"]' in css
        assert "padding:14px 16px !important" in css
        assert "border-radius:16px !important" in css
        assert "backdrop-filter:blur(14px) saturate(150%)" in css
        assert "label[data-baseweb=\"radio\"]:hover" in css
        assert "label[data-baseweb=\"radio\"]:has(input:checked)" in css
        assert "label[data-baseweb=\"checkbox\"]:has(input:checked)" in css
        assert "border-color:#3B82F6 !important" in css
        assert "0 0 0 1px #3B82F6" in css
        assert '[data-testid="stRadioCaption"] p' in css
        assert "font-size:16px !important;font-weight:700" in css
        assert "font-size:14px !important;font-weight:400" in css


def test_custom_sidebar_toggle_and_component_patterns():
    """19 Dec live: native collapse button element hi nahi tha sidebar
    me (showSidebarNavigation=false + stSidebarNav display:none), CSS
    pin se kuch nahi dikha. setup() ab apna glass toggle lagata hai jo
    html.ta-sidebar-closed toggle karta hai. Saath me shadcn/Aceternity/
    Magic UI se adapt kiye patterns: spotlight glow cards, KPI accent,
    pill tabs, sidebar nav active pill -- plain CSS, code copy nahi."""
    from algobot import ui
    desk = pathlib.Path("Trading_Desk.py").read_text(encoding="utf-8")
    src = pathlib.Path("algobot/ui.py").read_text(encoding="utf-8")
    assert "_install_sidebar_toggle()" in src
    assert 'btn.id = "ta-sidebar-toggle"' in src
    assert "ta-sidebar-closed" in src
    for css in (ui.GLASS_CSS, desk):
        assert "Component patterns final" in css
        assert "Custom sidebar toggle final" in css
        assert "html.ta-sidebar-closed [data-testid=\"stSidebar\"]{" in css
        assert "margin-left:-260px !important" in css
        assert "#ta-sidebar-toggle{" in css
        assert "left:208px !important" in css
        assert "html.ta-sidebar-closed #ta-sidebar-toggle{left:8px" in css
        # spotlight / magic-card glow + KPI + pill tabs + nav pill
        assert "radial-gradient(420px 180px at 50% -40px" in css
        assert "border-top:2px solid rgba(59,130,246,.75)" in css
        assert "font-variant-numeric:tabular-nums" in css
        assert '[data-baseweb="tab"][aria-selected="true"]' in css
        assert "border-radius:999px !important;padding:8px 16px" in css
        assert 'a[aria-current="page"]' in css
        assert "linear-gradient(120deg,rgba(37,99,235,.55),rgba(20,184,166,.35))" in css


def test_backtest_step1_three_horizontal_tabs():
    """20 Dec screenshot: Step 1 strategy sources (Tested & Ready-Made /
    AI Photo-to-Strategy / Load YAML) as a vertical radio list confused
    people. They are now three horizontal tabs (segmented control, since
    st.tabs cannot report the selected tab and Step 1 content depends on
    it), short labels on one row, selected tab gradient, phone stacks."""
    from algobot import ui
    page = pathlib.Path("pages/05_Backtest.py").read_text(encoding="utf-8")
    assert "st.segmented_control(" in page
    assert 'key="strategy_mode_tabs"' in page
    assert "MODE_TAB_LABELS" in page
    for label in ("🎯 Tested & Ready-Made", "📸 AI Photo-to-Strategy", "📁 Load YAML"):
        assert label in page
    # canonical session-state values unchanged for the rest of the page
    assert 'st.session_state["strategy_mode"]' in page
    css = ui.GLASS_CSS
    assert "Backtest Step 1 tabs final" in css
    assert ".st-key-strategy_mode_tabs" in css
    assert "flex:1 1 180px !important;min-height:52px" in css
    assert 'button[aria-pressed="true"]' in css
    assert "linear-gradient(120deg,#2563EB,#14B8A6)" in css
    assert "@media (max-width:640px)" in css
    assert "flex:1 1 100% !important" in css


def test_radio_cards_dom_proof_and_toggle_on_top():
    """20 Dec live after PR #39: strategy radio options still a plain
    list (newer Streamlit DOM has no data-baseweb="radio" label, so the
    card rule matched nothing) and the sidebar toggle was covered /
    unclickable (Streamlit sidebar/header stack above its z-index).
    Card CSS now matches the option label every way it can appear, and
    the toggle is pinned above every layer with inline styles too."""
    from algobot import ui
    desk = pathlib.Path("Trading_Desk.py").read_text(encoding="utf-8")
    src = pathlib.Path("algobot/ui.py").read_text(encoding="utf-8")
    for css in (ui.GLASS_CSS, desk):
        assert "Radio cards DOM-proof final" in css
        assert '[data-testid="stRadio"] div[role="radiogroup"]>label' in css
        assert '[data-testid="stRadioOption"]' in css
        assert 'label:has(input[type="radio"]:checked)' in css
        assert "Sidebar toggle on top final" in css
        assert "z-index:2147483000 !important;pointer-events:auto" in css
    # Inline pin uses !important priority now (plain cssText inline
    # styles lost to stylesheet !important on fresh-load home).
    assert 'btn.style.setProperty(prop, value, "important")' in src
    assert 'pin("z-index", "2147483000")' in src
    assert 'pin("pointer-events", "auto")' in src


def test_premium_logo_and_cards():
    """20 Dec: Himanshu asked for a better logo and better cards. New
    premium inline SVG (gradient tile, candlesticks, chart arrow) in
    header/sidebar (ui) and login/loading (appstate), logo glow, and
    premium glass cards: gradient edge light, deeper blur, glow shadow,
    consistent radius and tighter typography -- both CSS layers."""
    from algobot import ui
    desk = pathlib.Path("Trading_Desk.py").read_text(encoding="utf-8")
    appstate = pathlib.Path("algobot/appstate.py").read_text(encoding="utf-8")
    for svg_src in (ui._LOGO_SVG, appstate):
        assert 'class="ta-logo-svg"' in svg_src
        assert "taLogoBg" in svg_src and "taLogoLine" in svg_src
        assert "candlesticks" in svg_src or "rgba(20,184,166,.75)" in svg_src
    for css in (ui.GLASS_CSS, desk):
        assert "Premium logo + cards final" in css
        assert "drop-shadow(0 6px 16px rgba(37,99,235,.45))" in css
        assert "border-radius:18px !important" in css
        assert "rgba(147,197,253,.28)" in css
        assert "blur(16px) saturate(160%)" in css


def test_tabs_selected_cards_and_toggle_final():
    """20 Dec live PR #40: Step 1 tabs wrapped 2+1, selected tab/card
    highlight unclear (only the radio dot), HMA card wider than the
    rest, and the sidebar toggle click did not close the sidebar
    while covering the native button. Tabs now size their wrapper
    divs 1 1 0 in a nowrap full-width row, the selected rule matches
    the stRadioOption wrapper card itself, cards stretch equal width,
    and the toggle always flips html.ta-sidebar-closed itself from
    outside the sidebar instead of delegating to native chrome."""
    from algobot import ui
    desk = pathlib.Path("Trading_Desk.py").read_text(encoding="utf-8")
    src = pathlib.Path("algobot/ui.py").read_text(encoding="utf-8")
    for css in (ui.GLASS_CSS, desk):
        assert "Tabs + selected cards + toggle final" in css
        assert ".st-key-strategy_mode_tabs{width:100% !important" in css
        assert "flex-wrap:nowrap !important" in css
        assert 'div[role="group"]>*{' in css
        assert "flex:1 1 0 !important;min-width:0 !important" in css
        assert 'button[data-testid$="segmented_controlActive"]' in css
        assert '[data-testid="stRadioOption"]:has(input[type="radio"]:checked)' in css
        assert "align-items:stretch !important" in css
        assert "align-self:stretch !important" in css
        assert "#ta-sidebar-toggle{left:206px !important;top:10px !important" in css
        assert "html.ta-sidebar-closed #ta-sidebar-toggle{left:10px !important;top:10px !important}" in css
    # Toggle JS: no native delegation, stale button replaced, own class.
    assert "native.click()" not in src
    assert "stale.remove()" in src
    assert 'classList.toggle("ta-sidebar-closed")' in src
    assert '"206px"' in src


def test_daily_pnl_report_cards_and_download_button():
    """20 Dec screenshot: Daily P&L report was plain dashed text and the
    Download button was white-on-white (download buttons default to
    kind="secondary", pale background + white glass text). Report now
    renders glass KPI cards and every download button is blue gradient
    with white text, inner nodes included."""
    from algobot import ui
    page = pathlib.Path("pages/02_Journal_and_report.py").read_text(encoding="utf-8")
    assert "st.text(format_daily_report_text(report))" not in page
    for label in ("Trades closed", "Wins / Losses", "Before charges", "Charges",
                  "Net for the day", "Net since start", "Day as % of capital"):
        assert label in page
    assert "ta-pnl-grid" in page and "ta-pnl-card" in page
    css = ui.GLASS_CSS
    assert "Daily P&L report + download buttons final" in css
    assert '.stDownloadButton>button[kind="secondary"]' in css
    assert "linear-gradient(120deg,#2563EB,#14B8A6) !important;color:#fff" in css
    assert ".stDownloadButton>button p" in css
    assert ".ta-pnl-grid{display:grid" in css


def test_header_no_theme_toggle_big_logo_toggle_position():
    """20 Dec: right theme toggle removed (no use), new logo bigger in
    the top header, sidebar menu button nicer and positioned inside
    the menu bar when open, outside top-left when closed."""
    from algobot import ui
    src = pathlib.Path("algobot/ui.py").read_text(encoding="utf-8")
    assert "tradealgo_theme_toggle_top" not in src
    assert "Header final" in ui.GLASS_CSS
    assert ".st-key-utility_bar .ta-logo-svg{width:56px" in ui.GLASS_CSS
    assert "#ta-sidebar-toggle{left:206px !important;top:10px !important" in ui.GLASS_CSS
    assert "html.ta-sidebar-closed #ta-sidebar-toggle{left:10px !important;top:10px !important}" in ui.GLASS_CSS
    assert '"206px"' in src and "linear-gradient(135deg,#2563EB,#14B8A6)" in src


def test_toggle_fresh_load_home_not_clipped():
    """20 Dec live PR #42: fresh load/reload home par sidebar button
    sirf tiny clipped sliver dikha, click nahi hua; dusre page par
    theek. Jad: button sidebar ke andar (left:206) gaya lekin Desk ki
    sabse late CSS layer z-index 100008 par gira deti thi, sidebar
    stack button ko dhak deta tha; dusre pages par GLASS max z-index
    jeet-ta tha. Fix: dono layers ki final rule me max z-index +
    geometry lock, aur JS inline styles !important pin + fresh-load
    self-heal re-assert."""
    from algobot import ui
    desk = pathlib.Path("Trading_Desk.py").read_text(encoding="utf-8")
    src = pathlib.Path("algobot/ui.py").read_text(encoding="utf-8")
    for css in (ui.GLASS_CSS, desk):
        assert "Toggle fresh-load final" in css
        # Final rule (last #ta-sidebar-toggle geometry rule) locks
        # stacking above the sidebar, not just position.
        final = css.rsplit("#ta-sidebar-toggle{left:206px", 1)[1]
        assert "z-index:2147483000 !important" in final
        assert "min-width:44px !important;min-height:44px !important" in final
        assert "pointer-events:auto !important" in final
        assert "transform:none !important;clip-path:none !important" in final
    # JS pins with !important priority (plain inline loses to
    # stylesheet !important) and self-heals during fresh load.
    assert 'btn.style.setProperty(prop, value, "important")' in src
    assert 'pin("z-index", "2147483000")' in src
    assert 'pin("left", closed ? "10px"' in src
    assert "const heal = () => {" in src
    assert "btn.parentElement !== doc.body" in src
    assert "[50, 250, 750, 1500, 3000]" in src


def test_sweep_fixes_labels_select_table_sidebar():
    """20 Dec live sweep: labels dark-on-dark, select truncate, table
    clip, sidebar pill overflow, Dynamic Options error, Tick chart."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    ui_text = (root / "algobot" / "ui.py").read_text(encoding="utf-8")
    desk = (root / "Trading_Desk.py").read_text(encoding="utf-8")
    for text in (ui_text, desk):
        assert "Sweep fixes final" in text
        assert 'stWidgetLabel' in text and "#F2F6FF" in text
        assert "overflow-wrap:anywhere" in text
    dyn = (root / "pages" / "24_Dynamic_Options.py").read_text(encoding="utf-8")
    assert "Real option chain abhi nahi mili" in dyn
    assert 'st.error(f"Real option chain nahi mili' not in dyn
    tick = (root / "pages" / "25_Tick_Engine.py").read_text(encoding="utf-8")
    assert "zero=False" in tick
    charts = (root / "algobot" / "charts.py").read_text(encoding="utf-8")
    assert "spurious final bar" in charts


def test_css_never_renders_as_raw_text():
    """PR #44 regression: sweep CSS was appended after </style> in
    GLASS_CSS, so every page printed the CSS as raw text at the top
    and the label/select/table fixes never applied. Every string
    constant that carries a <style> block must contain ONLY style
    blocks -- any text outside them renders as visible page text."""
    import ast
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for rel in ("algobot/ui.py", "Trading_Desk.py"):
        tree = ast.parse((root / rel).read_text(encoding="utf-8"))
        checked = 0
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and "<style" in node.value
            ):
                checked += 1
                rest = re.sub(
                    r"<style.*?</style>", "", node.value, flags=re.S
                ).strip()
                assert not rest, (
                    f"{rel}:{node.lineno} has text outside <style> "
                    f"(renders as raw page text): {rest[:120]!r}"
                )
        assert checked >= 3, f"{rel}: expected several CSS blocks"
    # The sweep fixes themselves must sit inside the style block.
    glass = ui.GLASS_CSS
    assert glass.strip().endswith("</style>")
    assert glass.index("Sweep fixes final") < glass.rindex("</style>")
    assert 'stWidgetLabel' in glass and "overflow-wrap:anywhere" in glass
    # Tick Engine y-axis must show movement, not a flat 0-26000 line.
    tick = (root / "pages" / "25_Tick_Engine.py").read_text(encoding="utf-8")
    assert "zero=False, domain=[_lo - _pad, _hi + _pad]" in tick
    assert "st.line_chart" not in tick


def test_select_and_table_clip_final():
    """20 Dec live recheck after PR #45: Feedback select still showed
    "Trading Desk (hon..." and Agent table last column values clipped.
    Selects need real width on the page plus wrap on every DOM
    variant; the profiles table needs explicit column widths."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for rel in ("algobot/ui.py", "Trading_Desk.py"):
        text = (root / rel).read_text(encoding="utf-8")
        assert "Select/table clip final" in text
        assert '[role="combobox"] div' in text
        assert "overflow-wrap:break-word" in text
    fb = (root / "pages" / "08_Feedback.py").read_text(encoding="utf-8")
    assert "st.columns(3)" not in fb
    assert 'area = st.selectbox("Which page?"' in fb
    assert "st.columns([1.7, 1])" in fb
    agent = (root / "pages" / "26_Agent_Simulation_Lab.py").read_text(
        encoding="utf-8")
    assert "column_config={" in agent
    assert '"target multiplier": st.column_config.NumberColumn(' in agent
    assert 'format="%.2f"' in agent


def test_live_markets_closed_label_and_flat_tail():
    src = open("pages/22_Live_Markets.py").read()
    assert 'status["connected"] and _market_is_open()' in src
    assert "Market closed · last session data" in src
    charts = open("algobot/charts.py").read()
    assert "while len(d) > 1:" in charts
