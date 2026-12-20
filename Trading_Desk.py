"""TradeALGO Premium Trading Desk — institutional dark quantitative terminal."""
import streamlit as st
import pandas as pd

from algobot import charts, ui
from algobot.live_data import LiveDataError, delayed_label, fetch_delayed_chart, live_label
from algobot.live_market import INSTRUMENTS, get_market_hub, market_data_token

ui.setup("Trading Desk", "📈")


# ---------------------------------------------------------------------------
# Label honesty helpers. Navigation is the sidebar only (menu button
# removed 19 Dec); the LIVE-label gate stays inline so a cached
# algobot.live_data module can never label Saturday data LIVE.
# ---------------------------------------------------------------------------
def _label_is_really_live(as_of, now=None) -> bool:
    """True only Mon-Fri 09:15-15:30 IST with a tick at most 5 min old.

    Inline honesty gate: never trust a (possibly cached) live_data module
    to decide whether "LIVE" may be shown. Saturday / after-close / stale
    data is last-session data, whatever the feed claims.
    """
    try:
        ts = pd.Timestamp(as_of)
    except Exception:
        return False
    if pd.isna(ts):
        return False
    if ts.tzinfo is not None:
        ts = ts.tz_convert("Asia/Kolkata").tz_localize(None)
    if now is None:
        now = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None)
    now = pd.Timestamp(now)
    if now.tzinfo is not None:
        now = now.tz_convert("Asia/Kolkata").tz_localize(None)
    if now.weekday() >= 5 or ts.normalize() != now.normalize():
        return False
    minutes = now.hour * 60 + now.minute
    if not (9 * 60 + 15 <= minutes < 15 * 60 + 30):
        return False
    age_minutes = (now - ts).total_seconds() / 60
    return -1 <= age_minutes <= 5


def _honest_data_label(label: str, as_of) -> str:
    """Rewrite a LIVE label that fails _label_is_really_live()."""
    if label and label.startswith("LIVE") and not _label_is_really_live(as_of):
        try:
            stamp = pd.Timestamp(as_of).strftime("%d %b %Y %H:%M IST")
            return f"LAST SESSION · market closed · as of {stamp}"
        except Exception:
            return "LAST SESSION · market closed"
    return label


def _trim_post_close_bars(bars):
    """Drop candles starting at/after 15:30 IST (inline; see header note).

    The feed pads the close with flat 15:30-15:38 candles plus a 15:39
    drop artefact; neither is real trading and both wreck the chart tail
    and the "as of" label.
    """
    if bars is None or bars.empty:
        return bars
    idx = pd.DatetimeIndex(bars.index)
    if idx.tz is not None:
        idx = idx.tz_convert("Asia/Kolkata").tz_localize(None)
    return bars.loc[(idx.hour * 60 + idx.minute) < (15 * 60 + 30)]


# ---------------------------------------------------------------------------
# Institutional dark dashboard styling. Scoped to the Trading Desk page.
# ---------------------------------------------------------------------------
st.markdown("""
<style>
:root {
  --ta-bg: #060a10;
  --ta-panel: #0b121c;
  --ta-panel2: #0e1724;
  --ta-line: #182636;
  --ta-text: #f1f5f9;
  --ta-muted: #9fb0c3;
  --ta-blue: #3b82f6;
  --ta-cyan: #06b6d4;
  --ta-green: #10b981;
  --ta-red: #ef4444;
  --ta-amber: #f59e0b;
}

/* Base surface styling */
html, body, [data-testid="stAppViewContainer"], [data-testid="stAppViewContainer"] > section,
[data-testid="stApp"], .stApp {
  background: #060a10 !important;
  color: var(--ta-text) !important;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, Helvetica, Arial, sans-serif !important;
}

[data-testid="stAppViewContainer"] {
  background:
    radial-gradient(ellipse at 85% 0%, rgba(37, 99, 235, 0.10), transparent 40%),
    radial-gradient(ellipse at 15% 50%, rgba(6, 182, 212, 0.05), transparent 45%),
    linear-gradient(180deg, #060a10 0%, #080e16 60%, #060a10 100%) !important;
}

[data-testid="stMain"], [data-testid="stMainBlockContainer"] {
  background: transparent !important;
}

/* Zero out top spacing void and hide Streamlit chrome headers */
/* stHeader holds Streamlit's collapsed-sidebar toggle: never display:none
   it or the sidebar cannot be reopened. ui.py styles the toggle itself. */
header[data-testid="stHeader"] {
  display: block !important; background: transparent !important;
  pointer-events: none !important; overflow: visible !important;
}
[data-testid="stToolbar"] {
  display: none !important;
  height: 0 !important;
  min-height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
}

[data-testid="stElementContainer"]:has(> .stMarkdown > [data-testid="stMarkdownContainer"] > style:only-child),
[data-testid="stElementContainer"]:has(#tradealgo-top),
[data-testid="stElementContainer"].st-key-algobot_mobile_swipe_menu,
[data-testid="stElementContainer"]:has(iframe[title*="swipe" i]) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
}

.block-container,
[data-testid="stMainBlockContainer"],
.stMainBlockContainer {
  max-width: 1540px !important;
  padding: 0.2rem 1.25rem 3.5rem !important;
  background: transparent !important;
}


/* Top utility bar */
.ta-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  min-height: 52px;
  padding: 0 16px;
  border-radius: 12px;
  background: linear-gradient(180deg, #0d1522 0%, #080e17 100%);
  border: 1px solid #1c2b3d;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.35);
  margin-bottom: 12px;
}

.ta-brand-wrap {
  display: flex;
  align-items: center;
  gap: 12px;
}

.ta-brand {
  font-size: 1.18rem;
  font-weight: 900;
  letter-spacing: -0.02em;
  white-space: nowrap;
  color: #f8fafc;
  display: flex;
  align-items: center;
  gap: 8px;
}

.ta-brand b {
  color: #3b82f6;
  font-weight: 900;
}

.ta-live-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 8px;
  border-radius: 999px;
  background: rgba(16, 185, 129, 0.14);
  border: 1px solid rgba(16, 185, 129, 0.3);
  color: #10b981;
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.ta-pulse-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #10b981;
  box-shadow: 0 0 8px #10b981;
  animation: taPulse 2s infinite ease-in-out;
}

@keyframes taPulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.4; transform: scale(0.85); }
}

.ta-search {
  height: 38px;
  flex: 1;
  max-width: 440px;
  border: 1px solid #203144;
  border-radius: 9px;
  background: #0a111a;
  color: #9fb0c3;
  padding: 0 14px;
  font-size: 0.78rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  white-space: nowrap;
  overflow: hidden;
  transition: border-color 0.15s ease;
}

.ta-search:hover {
  border-color: #3b82f6;
}

.ta-search span {
  display: flex;
  align-items: center;
  gap: 8px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.ta-kbd {
  font-family: inherit;
  font-size: 0.75rem;
  padding: 2px 6px;
  border-radius: 4px;
  background: #162436;
  color: #94a3b8;
  border: 1px solid #283e54;
  font-weight: 700;
}

.ta-market {
  display: flex;
  align-items: center;
  gap: 20px;
}

.ta-market-item {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}

.ta-market-item small {
  color: #9fb0c3;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.ta-market-item strong {
  color: #f1f5f9;
  font-size: 0.86rem;
  font-weight: 750;
  font-variant-numeric: tabular-nums;
  display: flex;
  align-items: center;
  gap: 6px;
}

.ta-tag {
  font-size: 0.80rem;
  font-weight: 700;
  font-style: normal;
  padding: 1px 5px;
  border-radius: 4px;
}

.ta-tag.up {
  color: #10b981;
  background: rgba(16, 185, 129, 0.12);
}

.ta-tag.down {
  color: #ef4444;
  background: rgba(239, 68, 68, 0.12);
}

.ta-user {
  display: flex;
  align-items: center;
  gap: 10px;
  padding-left: 16px;
  border-left: 1px solid #1a2838;
}

.ta-avatar {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: linear-gradient(135deg, #2563eb, #1d4ed8);
  color: #fff;
  font-weight: 800;
  font-size: 0.85rem;
  box-shadow: 0 2px 8px rgba(37, 99, 235, 0.4);
}

.ta-user-meta {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.ta-user-meta b {
  font-size: 0.82rem;
  color: #f1f5f9;
}

.ta-user-meta small {
  font-size: 0.75rem;
  color: #06b6d4;
  font-weight: 700;
  letter-spacing: 0.04em;
}

/* Institutional safety strip */
.ta-safety-strip {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 8px 16px;
  border-radius: 10px;
  background: linear-gradient(90deg, rgba(6, 78, 59, 0.22) 0%, rgba(15, 23, 42, 0.6) 100%);
  border: 1px solid rgba(16, 185, 129, 0.3);
  color: #d1fae5;
  font-size: 0.80rem;
  margin-bottom: 14px;
}

.ta-safety-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.ta-safety-left span {
  color: #10b981;
  font-size: 0.78rem;
}

.ta-safety-left b {
  font-weight: 800;
  letter-spacing: 0.06em;
  color: #f1f5f9;
}

.ta-safety-left em {
  font-style: normal;
  padding: 2px 8px;
  border-radius: 999px;
  background: rgba(16, 185, 129, 0.2);
  border: 1px solid rgba(16, 185, 129, 0.4);
  color: #10b981;
  font-size: 0.75rem;
  font-weight: 800;
}

.ta-safety-msg {
  color: #94a3b8;
  font-size: 0.80rem;
}

.ta-safety-tag {
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.08em;
  padding: 3px 8px;
  border-radius: 6px;
  background: rgba(37, 99, 235, 0.15);
  border: 1px solid rgba(37, 99, 235, 0.35);
  color: #60a5fa;
  white-space: nowrap;
}

/* Hero Section */
.ta-hero {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(280px, 0.75fr);
  gap: 24px;
  align-items: center;
  padding: 20px 28px;
  border-radius: 16px;
  background:
    radial-gradient(circle at 80% 20%, rgba(37, 99, 235, 0.15), transparent 45%),
    linear-gradient(135deg, #0b131f 0%, #070d15 100%);
  border: 1px solid #1c2d40;
  box-shadow: 0 16px 45px rgba(0, 0, 0, 0.3);
  margin-bottom: 14px;
  position: relative;
  overflow: hidden;
}

.ta-hero::after {
  content: "";
  position: absolute;
  right: 0;
  top: 0;
  width: 48%;
  height: 100%;
  opacity: 0.22;
  background:
    linear-gradient(90deg, transparent, #1166d0),
    repeating-linear-gradient(0deg, transparent 0 32px, rgba(59, 130, 246, 0.15) 33px),
    repeating-linear-gradient(90deg, transparent 0 48px, rgba(59, 130, 246, 0.12) 49px);
  clip-path: polygon(25% 0, 100% 0, 100% 100%, 0 100%);
  pointer-events: none;
}

.ta-hero-content {
  position: relative;
  z-index: 2;
}

.ta-kicker {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 12px;
  border-radius: 999px;
  background: rgba(14, 25, 38, 0.85);
  border: 1px solid #22374d;
  color: #94a3b8;
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.ta-kicker-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #38bdf8;
  box-shadow: 0 0 8px #38bdf8;
}

.ta-hero-title {
  margin: 10px 0 6px;
  font-size: 1.85rem;
  line-height: 1.1;
  font-weight: 850;
  letter-spacing: -0.04em;
  color: #f8fafc;
}

.ta-hero-accent {
  background: linear-gradient(90deg, #38bdf8 0%, #3b82f6 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.ta-hero-sub {
  color: #94a3b8;
  font-size: 0.88rem;
  line-height: 1.55;
  margin: 0 0 14px;
  max-width: 580px;
}

.ta-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.ta-btn {
  display: inline-flex;
  align-items: center;
  padding: 10px 18px;
  border-radius: 9px;
  font-weight: 750;
  font-size: 0.80rem;
  text-decoration: none;
  transition: all 0.16s ease;
}

.ta-btn.primary {
  background: #2563eb;
  color: #ffffff;
  box-shadow: 0 4px 14px rgba(37, 99, 235, 0.4);
}

.ta-btn.primary:hover {
  background: #1d4ed8;
  transform: translateY(-1px);
  box-shadow: 0 6px 18px rgba(37, 99, 235, 0.5);
  color: #ffffff;
}

.ta-btn.secondary {
  background: #0f1826;
  color: #cbd5e1;
  border: 1px solid #24364b;
}

.ta-btn.secondary:hover {
  background: #152233;
  border-color: #3b82f6;
  color: #f8fafc;
  transform: translateY(-1px);
}

/* Right HUD Card */
.ta-hero-hud {
  position: relative;
  z-index: 2;
  display: flex;
  justify-content: flex-end;
}

.ta-hud-card {
  width: 100%;
  max-width: 320px;
  padding: 18px 20px;
  border-radius: 14px;
  background: rgba(11, 19, 31, 0.85);
  border: 1px solid #1e3044;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
  backdrop-filter: blur(10px);
}

.ta-hud-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid #1a2a3c;
}

.ta-hud-head span.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #10b981;
  box-shadow: 0 0 6px #10b981;
}

.ta-hud-title {
  color: #9fb0c3;
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.1em;
  text-transform: uppercase;
}

.ta-hud-body {
  display: grid;
  gap: 8px;
  margin-bottom: 14px;
}

.ta-hud-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.80rem;
}

.ta-hud-row span {
  color: #9fb0c3;
  font-weight: 600;
}

.ta-hud-row b {
  color: #f1f5f9;
  font-weight: 750;
  font-size: 0.75rem;
}

.ta-hud-row b.green { color: #10b981; }
.ta-hud-row b.blue { color: #38bdf8; }

.ta-hud-mantra {
  padding-top: 10px;
  border-top: 1px solid #1a2a3c;
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
}

.ta-mantra-text {
  font-size: 0.78rem;
  font-weight: 800;
  line-height: 1.35;
  letter-spacing: 0.08em; white-space: nowrap;
  color: #94a3b8;
}

.ta-mantra-em {
  color: #10b981;
  font-size: 0.88rem;
  font-weight: 900;
  letter-spacing: 0.04em;
}

/* KPI metric cards */
.ta-kpis {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 14px;
}

.ta-kpi {
  padding: 12px 16px;
  border-radius: 12px;
  background: linear-gradient(145deg, #0c1420 0%, #080d15 100%);
  border: 1px solid #1a2838;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
  transition: all 0.18s ease;
}

.ta-kpi:hover {
  border-color: #2563eb;
  transform: translateY(-2px);
  box-shadow: 0 10px 28px rgba(37, 99, 235, 0.15);
}

.ta-kpi-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.ta-kpi-icon {
  font-size: 1.25rem;
}

.ta-kpi-label {
  color: #9fb0c3;
  font-size: 0.75rem;
  font-weight: 750;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  flex: 1;
  margin-left: 8px;
}

.ta-kpi-badge {
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.04em;
  padding: 2px 6px;
  border-radius: 4px;
  background: #132030;
  color: #9fb0c3;
}

.ta-kpi-badge.up {
  background: rgba(16, 185, 129, 0.12);
  color: #10b981;
}

.ta-kpi-badge.down {
  background: rgba(239, 68, 68, 0.12);
  color: #ef4444;
}

.ta-kpi-value {
  color: #f8fafc;
  font-size: 1.25rem;
  font-weight: 850;
  font-variant-numeric: tabular-nums;
  line-height: 1.15;
  margin-bottom: 4px;
}

.ta-kpi-delta {
  font-size: 0.75rem;
  color: #9fb0c3;
  font-weight: 600;
}

.ta-kpi-delta.ta-up { color: #10b981; }
.ta-kpi-delta.ta-down { color: #ef4444; }

/* Grid Layout */
.ta-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 340px;
  gap: 14px;
  align-items: start;
}

/* Card Surface */
.ta-card {
  border: 1px solid #1a2838;
  border-radius: 14px;
  background: linear-gradient(145deg, #0b131e 0%, #070c14 100%);
  padding: 18px 20px;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.22);
  margin-bottom: 14px;
}

.ta-card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
}

.ta-card-head h3 {
  margin: 0;
  font-size: 0.98rem;
  font-weight: 750;
  color: #f1f5f9;
  letter-spacing: -0.01em;
}

.ta-card-head span {
  color: #9fb0c3;
  font-size: 0.78rem;
  font-weight: 600;
}

.ta-range {
  display: flex;
  border: 1px solid #1e2e40;
  border-radius: 7px;
  overflow: hidden;
  background: #091018;
}

.ta-range span {
  padding: 5px 9px;
  color: #9fb0c3;
  font-size: 0.75rem;
  font-weight: 700;
  border-right: 1px solid #1e2e40;
  cursor: pointer;
}

.ta-range span:last-child {
  border-right: none;
}

.ta-range span.active {
  background: #2563eb;
  color: #ffffff;
}

/* SVG Market Chart */
.ta-chart {
  height: 225px;
  position: relative;
  border-radius: 10px;
  background:
    linear-gradient(rgba(30, 48, 68, 0.16) 1px, transparent 1px),
    linear-gradient(90deg, rgba(30, 48, 68, 0.16) 1px, transparent 1px);
  background-size: 8% 25%;
  overflow: hidden;
  border: 1px solid #14202e;
}

.ta-chart svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

.ta-chart-legend {
  display: flex;
  align-items: center;
  gap: 18px;
  color: #9fb0c3;
  font-size: 0.75rem;
  margin-top: 10px;
}

.ta-legend-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 6px;
}

.ta-legend-dot.blue { background: #3b82f6; box-shadow: 0 0 8px rgba(59, 130, 246, 0.6); }
.ta-legend-dot.gray { background: #9fb0c3; }

/* Activity & Pipelines */
.ta-pipeline {
  display: grid;
  gap: 9px;
}

.ta-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  border-radius: 8px;
  background: rgba(14, 23, 35, 0.6);
  border: 1px solid #162332;
  color: #cbd5e1;
  font-size: 0.75rem;
  transition: background 0.15s ease;
}

.ta-row:hover {
  background: rgba(18, 30, 45, 0.85);
  border-color: #21354a;
}

.ta-row-left {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.ta-row-left span {
  font-weight: 700;
  color: #e2e8f0;
}

.ta-row-left small {
  color: #9fb0c3;
  font-size: 0.75rem;
}

.ta-badge-state {
  font-size: 0.75rem;
  font-weight: 800;
  padding: 3px 8px;
  border-radius: 5px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.ta-badge-state.connected {
  color: #10b981;
  background: rgba(16, 185, 129, 0.14);
  border: 1px solid rgba(16, 185, 129, 0.3);
}

.ta-badge-state.ready {
  color: #38bdf8;
  background: rgba(56, 189, 248, 0.12);
  border: 1px solid rgba(56, 189, 248, 0.28);
}

.ta-badge-state.safe {
  color: #f59e0b;
  background: rgba(245, 158, 11, 0.12);
  border: 1px solid rgba(245, 158, 11, 0.28);
}

/* Quick Actions Cards */
.ta-quick-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

/* Risk controls list */
.ta-list {
  display: grid;
  gap: 8px;
}

.ta-risk-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  border-radius: 7px;
  background: #091018;
  border: 1px solid #162332;
  font-size: 0.80rem;
}

.ta-risk-item span {
  color: #cbd5e1;
  display: flex;
  align-items: center;
  gap: 6px;
}

.ta-risk-item span i {
  color: #10b981;
  font-style: normal;
  font-weight: 900;
}

.ta-risk-item small {
  color: #9fb0c3;
  font-size: 0.75rem;
}

.ta-safe-tag {
  display: inline-block;
  padding: 3px 8px;
  border-radius: 999px;
  border: 1px solid rgba(16, 185, 129, 0.35);
  background: rgba(16, 185, 129, 0.12);
  color: #10b981;
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.04em;
}

/* Footer */
.ta-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: #9fb0c3;
  font-size: 0.80rem;
  padding: 16px 4px;
  border-top: 1px solid #152230;
  margin-top: 10px;
}

.ta-footer a {
  color: #9fb0c3;
  text-decoration: none;
  margin-left: 14px;
}

.ta-footer a:hover {
  color: #38bdf8;
}

/* Responsive queries */
@media (max-width: 960px) {
  .ta-market { display: none; }
  .ta-hero { grid-template-columns: 1fr; padding: 24px 20px; }
  .ta-hero-hud { justify-content: flex-start; }
  .ta-hud-card { max-width: 100%; }
  .ta-kpis { grid-template-columns: 1fr 1fr; }
  .ta-grid { grid-template-columns: 1fr; }
}

@media (max-width: 600px) {
  .ta-search { display: none; }
  .ta-safety-strip { flex-direction: column; align-items: flex-start; gap: 6px; }
  .ta-hero-title { font-size: 1.85rem; }
  .ta-kpis { grid-template-columns: 1fr 1fr; gap: 10px; }
  .ta-hero-hud { display: none; }
  .ta-btn { min-height: 44px; display: inline-flex; align-items: center; }
  .ta-footer { flex-direction: column; gap: 8px; align-items: flex-start; }
  .ta-footer a { display: inline-flex; align-items: center; min-height: 44px; margin-left: 0; margin-right: 14px; }
}

.ta-btn, .ta-btn:hover, .ta-footer a { text-decoration: none !important; }
.ta-status-note { color: #9fb0c3; font-size: 0.80rem; white-space: nowrap; }
.ta-step-num { display:inline-grid; place-items:center; width:26px; height:26px; border-radius:50%;
  background:#2563eb; color:#fff; font-weight:800; font-size:0.80rem; margin-bottom:6px; }
.ta-step-title { font-weight:800; color:#f1f5f9; font-size:0.95rem; margin-bottom:4px; }
.ta-step-text { color:#9fb0c3; font-size:0.85rem; line-height:1.45; margin-bottom:10px; }
@media (max-width: 600px) {
  .ta-hero { padding: 16px; }
  /* Guest / Paper account stays visible on phones, just compact. */
  .ta-user { display: flex; }
  .ta-status-note { white-space: normal; }
  .ta-topbar { flex-wrap: wrap; padding: 10px 12px; gap: 8px; }
}

/* Formatting pass: align desk with shared spacing/type scale */
.block-container,[data-testid="stMainBlockContainer"]{max-width:1440px !important;padding:1rem clamp(.85rem,2.5vw,1.75rem) 4.5rem !important;}
.ta-topbar{flex-wrap:wrap !important;height:auto !important;min-height:58px !important;padding:.6rem .9rem !important;row-gap:.5rem !important;}
.ta-brand{white-space:normal !important;}
.ta-market{flex-wrap:wrap !important;gap:.75rem 1.1rem !important;}
.ta-status-note{white-space:normal !important;line-height:1.45 !important;}
button p{white-space:normal !important;overflow:visible !important;text-overflow:clip !important;}
@media (max-width:768px){.block-container,[data-testid="stMainBlockContainer"]{padding:.75rem .8rem 4.5rem !important;}}
/* Radio cards DOM-proof final (20 Dec live: strategy options still a
   plain list after PR #39 -- newer Streamlit DOM no longer puts
   data-baseweb="radio" on the option label, so the card rule matched
   nothing). Match the option label every way it can appear: BaseWeb
   label, stRadioOption testid, or any label wrapping a radio input. */
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]{
 display:flex !important;flex-direction:column !important;gap:12px !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]>label,
[data-testid="stMain"] [data-testid="stRadio"] [data-testid="stRadioOption"],
[data-testid="stMain"] [data-testid="stCheckbox"]>label,
[data-testid="stMain"] [data-testid="stCheckbox"] [data-testid="stCheckboxOption"]{
 display:flex !important;align-items:flex-start !important;gap:12px !important;
 width:100% !important;box-sizing:border-box !important;margin:0 !important;
 padding:14px 16px !important;cursor:pointer !important;
 background:linear-gradient(150deg,rgba(23,32,51,.72),rgba(11,18,38,.62)) !important;
 -webkit-backdrop-filter:blur(14px) saturate(150%);backdrop-filter:blur(14px) saturate(150%);
 border:1px solid rgba(255,255,255,.16) !important;border-radius:16px !important;
 box-shadow:0 8px 24px rgba(0,0,0,.30),inset 0 1px 0 rgba(255,255,255,.12) !important;
 transition:border-color .15s ease,background .15s ease,transform .15s ease,box-shadow .15s ease !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]>label:hover,
[data-testid="stMain"] [data-testid="stCheckbox"]>label:hover{
 border-color:rgba(96,165,250,.65) !important;transform:translateY(-1px) !important;
 background:linear-gradient(150deg,rgba(30,45,74,.80),rgba(15,26,52,.70)) !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]>label:has(input[type="radio"]:checked),
[data-testid="stMain"] [data-testid="stCheckbox"]>label:has(input[type="checkbox"]:checked){
 border-color:#3B82F6 !important;
 background:linear-gradient(150deg,rgba(37,99,235,.34),rgba(20,184,166,.16)) !important;
 box-shadow:0 0 0 1px #3B82F6,0 10px 28px rgba(37,99,235,.35),inset 0 1px 0 rgba(255,255,255,.18) !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]>label p,
[data-testid="stMain"] [data-testid="stCheckbox"]>label p{
 font-size:16px !important;font-weight:700 !important;line-height:1.35 !important;
 color:#FFFFFF !important;margin:0 !important}
[data-testid="stMain"] [data-testid="stRadio"] [data-testid="stRadioCaption"],
[data-testid="stMain"] [data-testid="stRadio"] [data-testid="stRadioCaption"] p,
[data-testid="stMain"] [data-testid="stCheckbox"] [data-testid="stCheckboxCaption"],
[data-testid="stMain"] [data-testid="stCheckbox"] [data-testid="stCheckboxCaption"] p{
 font-size:14px !important;font-weight:400 !important;line-height:1.5 !important;
 color:#C3CFE3 !important;margin:4px 0 0 !important}
/* Sidebar toggle on top final (20 Dec live: toggle covered, click
   nahi hota -- Streamlit sidebar/header stack above z-index 100008).
   Pin it above every Streamlit layer and force pointer events. */
#ta-sidebar-toggle{
 z-index:2147483000 !important;pointer-events:auto !important;
 visibility:visible !important;opacity:1 !important}
/* Premium logo + cards final (20 Dec: Himanshu asked for a better logo
   and better cards). Logo gets a soft glow; cards get a gradient edge
   light, deeper glass, consistent radius/padding and tighter type. */
.ta-logo-svg{
 filter:drop-shadow(0 6px 16px rgba(37,99,235,.45)) drop-shadow(0 2px 6px rgba(20,184,166,.35)) !important}
[data-testid="stMain"] [data-testid="stMetric"],
[data-testid="stMain"] .ab-card,
[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stMain"] [data-testid="stExpander"],
[data-testid="stMain"] [data-testid="stForm"]{
 border-radius:18px !important;
 border:1px solid rgba(147,197,253,.28) !important;
 background:
  radial-gradient(520px 200px at 50% -60px,rgba(59,130,246,.20),transparent 70%),
  linear-gradient(155deg,rgba(29,43,79,.78),rgba(11,18,38,.66)) !important;
 -webkit-backdrop-filter:blur(16px) saturate(160%);backdrop-filter:blur(16px) saturate(160%);
 box-shadow:0 18px 42px rgba(0,0,0,.42),0 0 0 1px rgba(255,255,255,.05),
  inset 0 1px 0 rgba(255,255,255,.20),inset 0 -1px 0 rgba(20,184,166,.14) !important}
[data-testid="stMain"] [data-testid="stMetric"]{padding:16px 18px !important}
[data-testid="stMain"] [data-testid="stMetricValue"]{
 font-size:1.7rem !important;font-weight:800 !important;color:#FFFFFF !important;
 text-shadow:0 2px 14px rgba(59,130,246,.35) !important}
[data-testid="stMain"] h1,[data-testid="stMain"] h2,[data-testid="stMain"] h3{
 letter-spacing:-.015em !important;color:#FFFFFF !important}
[data-testid="stMain"] h3{font-size:1.25rem !important;font-weight:800 !important;
 margin-top:1.4rem !important;margin-bottom:.7rem !important}
[data-testid="stMain"] p{line-height:1.6 !important}
</style>
""", unsafe_allow_html=True)

# Glass override for the desk's own panels (same glass system as ui.GLASS_CSS).
st.markdown("""
<style>
[data-testid="stAppViewContainer"]{
 background:
  radial-gradient(900px 520px at 12% -10%,rgba(124,58,237,.38),transparent 60%),
  radial-gradient(820px 520px at 92% 0%,rgba(20,184,166,.30),transparent 60%),
  linear-gradient(160deg,#070B18 0%,#0B1226 55%,#07131C 100%) !important;
 background-attachment:fixed !important}
.ta-panel,.ta-card,.ta-kpi,.ta-hero,.ta-topbar,.ta-risk-item,.ta-safety-strip,.ta-pipeline{
 background:linear-gradient(150deg,rgba(23,32,51,.72),rgba(11,18,38,.62)) !important;
 -webkit-backdrop-filter:blur(14px) saturate(150%);backdrop-filter:blur(14px) saturate(150%);
 border:1px solid rgba(255,255,255,.16) !important;border-radius:18px !important;
 box-shadow:0 12px 34px rgba(0,0,0,.38),inset 0 1px 0 rgba(255,255,255,.14) !important}
@media (max-width:700px){
 .ta-panel,.ta-card,.ta-kpi,.ta-hero,.ta-topbar,.ta-risk-item,.ta-safety-strip,.ta-pipeline{
  -webkit-backdrop-filter:blur(10px) saturate(140%);backdrop-filter:blur(10px) saturate(140%)}
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 1. Top bar: real status only, no invented market values or fake search.
# ---------------------------------------------------------------------------
token = market_data_token()


def _feed_state(feed_token, hub_status=None):
    """Single source of truth for every market-feed status string on this page.

    Derived once from the token + hub connection state, so the topbar, desk
    status, workflow and body copy can never disagree (e.g. "configured" in
    the header while the body says "not configured" during CONNECTING).
    """
    hub_status = hub_status or {}
    if not feed_token:
        return {
            "label": "Market feed not configured",
            "hud": "NOT CONFIGURED",
            "status_text": "Not configured",
            "no_price_message": "Market feed is not configured, so there are no live prices to show.",
            "chart_message": "No live chart to show yet — the market feed is not configured, and we will not draw a fake one.",
            "detail": "Feed token not configured",
        }
    if hub_status.get("connected"):
        return {
            "label": "Market feed live",
            "hud": "LIVE",
            "status_text": "LIVE",
            "no_price_message": "Market feed is connected, but no live prices are available yet — the market may be closed.",
            "chart_message": "No live chart to show yet — the market feed is connected, but no candles are available yet, and we will not draw a fake one.",
            "detail": "Upstox live market feed",
        }
    if hub_status.get("auth_error"):
        return {
            "label": "Market feed token expired — refresh karo",
            "hud": "TOKEN EXPIRED",
            "status_text": "TOKEN EXPIRED",
            "no_price_message": "Upstox token expired ho gaya hai (access token roz expire hota hai). "
                                "Neeche delayed real chart dikh raha hai; live ke liye token refresh karo.",
            "chart_message": "Live chart nahi hai kyunki Upstox token expired hai.",
            "detail": "Upstox token expired · " + (hub_status.get("error_detail") or "refresh needed"),
        }
    started_at = hub_status.get("started_at")
    if started_at is not None and not hub_status.get("last_error"):
        try:
            from datetime import datetime, timezone
            age = (datetime.now(timezone.utc) - started_at).total_seconds()
        except Exception:
            age = 0
        if age > 45:
            return {
                "label": "Market feed could not connect — delayed real data below",
                "hud": "DELAYED",
                "status_text": "DELAYED",
                "no_price_message": "Live feed 45 second me connect nahi hua, isliye delayed real data dikha rahe hain.",
                "chart_message": "Live chart connect nahi hua.",
                "detail": "Upstox feed timeout · delayed fallback",
            }
    if hub_status.get("last_error"):
        return {
            "label": "Market feed error",
            "hud": "ERROR",
            "status_text": "ERROR",
            "no_price_message": "Market feed is configured but could not connect, so there are no live prices to show.",
            "chart_message": "No live chart to show yet — the market feed is configured but could not connect, and we will not draw a fake one.",
            "detail": "Upstox feed error · " + (hub_status.get("error_hint") or hub_status.get("error_detail") or "connection error"),
        }
    return {
        "label": "Market feed connecting",
        "hud": "CONNECTING",
        "status_text": "CONNECTING",
        "no_price_message": "Market feed is configured and connecting, so there are no live prices to show yet.",
        "chart_message": "No live chart to show yet — the market feed is configured and connecting, and we will not draw a fake one.",
        "detail": "Upstox feed configured · connecting",
    }


# Topbar and hero are rendered through placeholders filled after the hub
# status is known, so every status string comes from one _feed_state() call.
topbar_slot = st.empty()
topbar_template = """
<div class="ta-topbar">
  <div class="ta-brand-wrap">
    <div class="ta-brand">📈 Trade<b>ALGO</b></div>
    <span class="ta-live-badge">PAPER ONLY</span>
  </div>
  <div class="ta-status-note">{label} · Live orders OFF</div>
  <div class="ta-user">
    <span class="ta-avatar">G</span>
    <div class="ta-user-meta">
      <b>Guest</b>
      <small>PAPER ACCOUNT</small>
    </div>
  </div>
</div>
"""

# ---------------------------------------------------------------------------
# 2. Safety strip (one clear status; wording kept explicit for safety tests)
# ---------------------------------------------------------------------------
st.markdown("""
<div class="ta-safety-strip">
  <div class="ta-safety-left">
    <span>●</span>
    <b>Paper only · Live orders: OFF</b>
    <em>NO LIVE ORDERS</em>
  </div>
  <div class="ta-safety-msg">
    No live orders are placed here. This desk only visualizes data for research, backtesting and paper practice.
  </div>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 3. Compact hero: one clear first action, matching sidebar names.
# ---------------------------------------------------------------------------
hero_slot = st.empty()
hero_template = """
<section class="ta-hero">
  <div class="ta-hero-content">
    <div class="ta-kicker"><span class="ta-kicker-dot"></span> MARKET DESK · RESEARCH &amp; PAPER TRADING</div>
    <h1 class="ta-hero-title">Trade with Mathematical Clarity.<br><span class="ta-hero-accent">Test every strategy before trusting real capital.</span></h1>
    <p class="ta-hero-sub">Backtest with Indian market costs, reality-check the edge, then practise with fake money.</p>
    <div class="ta-actions">
      <a class="ta-btn primary" href="#start-here">Start with a sample Backtest ↓</a>
      <a class="ta-btn secondary" href="#workspace">See the workflow</a>
    </div>
  </div>
  <div class="ta-hero-hud">
    <div class="ta-hud-card">
      <div class="ta-hud-head">
        <span class="dot"></span>
        <span class="ta-hud-title">DESK STATUS</span>
      </div>
      <div class="ta-hud-body">
        <div class="ta-hud-row"><span>EXECUTION MODE</span><b>PAPER ONLY</b></div>
        <div class="ta-hud-row"><span>LIVE ORDERS</span><b class="green">OFF</b></div>
        <div class="ta-hud-row"><span>MARKET FEED</span><b class="blue">{hud}</b></div>
      </div>
      <div class="ta-hud-mantra">
        <div class="ta-mantra-text">DISCIPLINE BEATS EMOTION</div>
      </div>
    </div>
  </div>
</section>
"""

# ---------------------------------------------------------------------------
# 4. Market controls & live hub data (only when a feed token exists)
# ---------------------------------------------------------------------------
market_label = list(INSTRUMENTS)[0]
timeframe = 1
window = 240
st.markdown('<div id="desk-controls"></div>', unsafe_allow_html=True)
c1, c2, c3 = st.columns([1.4, 1, 1.1])
with c1:
    market_label = st.selectbox("Market Instrument", list(INSTRUMENTS), index=0, key="desk_upstox_market")
with c2:
    timeframe = st.selectbox("Candle Timeframe", [1, 3, 5, 15, 30], index=0, format_func=lambda x: f"{x} min", key="desk_timeframe")
with c3:
    window = st.slider("Historical Window (candles)", 60, 500, 240, step=20, key="desk_upstox_window")

latest = None
bars = pd.DataFrame()
analysis = pd.DataFrame()
hub_status = {}
if token:
    instrument_key = INSTRUMENTS[market_label]
    hub = get_market_hub(token)
    hub.start([instrument_key])
    hub_status = hub.status()
    latest = hub.latest(instrument_key)
    bars = hub.snapshot(instrument_key, max_bars=window, interval_minutes=timeframe, latest_session_only=True, allow_live_fallback=True)

bars_source = "upstox" if not bars.empty else ""
if bars.empty:
    # Real delayed fallback (free Yahoo data; last session on weekends).
    # Honest DELAYED / LAST SESSION label everywhere, never presented as live.
    @st.cache_data(ttl=300, show_spinner=False)
    def _delayed(label, tf, win):
        try:
            df, _asof = fetch_delayed_chart(label, tf, win)
            return df
        except LiveDataError:
            return pd.DataFrame()
    bars = _delayed(market_label, timeframe, window)
    bars_source = "yahoo" if not bars.empty else ""
    data_label = delayed_label(bars.index[-1]) if not bars.empty else ""
else:
    data_label = live_label(bars.index[-1])

# Post-close trim (inline helper — cached live_data may not have it yet):
# drop flat 15:30-15:38 padding + 15:39 artefact, then recompute the label
# from the trimmed last real bar and apply the inline LIVE honesty gate.
if not bars.empty:
    _trimmed = _trim_post_close_bars(bars)
    if len(_trimmed) != len(bars):
        bars = _trimmed
        if bars.empty:
            data_label = "LAST SESSION · market closed"
        elif bars_source == "yahoo":
            data_label = delayed_label(bars.index[-1])
        else:
            data_label = live_label(bars.index[-1])
    if not bars.empty:
        data_label = _honest_data_label(data_label, bars.index[-1])

if not bars.empty:
    def _wma(series, period):
        period = max(1, int(period))
        weights = pd.Series(range(1, period + 1), dtype=float)
        return series.rolling(period, min_periods=period).apply(
            lambda v: float((v * weights.to_numpy()).sum() / weights.sum()), raw=True
        )
    period = 21
    half = max(1, period // 2)
    root = max(1, int(round(period ** 0.5)))
    analysis = bars.copy()
    if "volume" not in analysis.columns:
        analysis["volume"] = 0.0
    analysis["HMA"] = _wma((2 * _wma(analysis["close"], half) - _wma(analysis["close"], period)), root)
    rng = (analysis["high"] - analysis["low"]).replace(0, pd.NA)
    loc = (((2 * analysis["close"]) - analysis["high"] - analysis["low"]) / rng).clip(-1, 1).fillna(0)
    analysis["Order-flow delta"] = analysis["volume"].fillna(0) * loc
    analysis["Cumulative delta"] = analysis["Order-flow delta"].cumsum()

feed = _feed_state(token, hub_status)
if feed["status_text"] == "LIVE" and not data_label.startswith("LIVE"):
    # Hub connected != live data: Saturday / stale tick is last session.
    feed = {**feed, "label": "Market closed · last session data below",
            "hud": "LAST SESSION", "status_text": "LAST SESSION"}
status_text = feed["status_text"]
topbar_slot.markdown(topbar_template.format(label=feed["label"]), unsafe_allow_html=True)
hero_slot.markdown(hero_template.format(hud=feed["hud"]), unsafe_allow_html=True)

is_live_data = data_label.startswith("LIVE")
# Price must come from the same source as the chart bars — mixing a Yahoo
# chart close with an Upstox tick (or a stale post-close tick) showed an
# ~Rs80 gap. Only a fresh live Upstox tick may override the bar close.
price = float(bars["close"].iloc[-1]) if not bars.empty else None
if bars_source == "upstox" and latest and _label_is_really_live(latest.get("datetime")):
    price = float(latest["price"])
change = (price - float(bars["close"].iloc[-2])) if price is not None and len(bars) >= 2 else None
hma = float(analysis["HMA"].dropna().iloc[-1]) if not analysis.empty and analysis["HMA"].notna().any() else None
flow = float(analysis["Order-flow delta"].iloc[-1]) if not analysis.empty else None
as_of = ""
if not bars.empty:
    try:
        as_of = bars.index[-1].strftime("%d %b %H:%M")
    except Exception:
        as_of = str(bars.index[-1])

# ---------------------------------------------------------------------------
# 5. Start here: real KPIs when data exists, otherwise a 3-step checklist.
# ---------------------------------------------------------------------------
st.markdown('<div id="start-here"></div>', unsafe_allow_html=True)
if price is not None:
    def metric_card(icon: str, label: str, value: str, delta: str = "", tone: str = "", badge: str = ""):
        badge_html = f'<span class="ta-kpi-badge {tone}">{badge}</span>' if badge else ""
        return f"""<div class="ta-kpi">
          <div class="ta-kpi-top">
            <span class="ta-kpi-icon">{icon}</span>
            <div class="ta-kpi-label">{label}</div>
            {badge_html}
          </div>
          <div class="ta-kpi-value">{value}</div>
          <div class="ta-kpi-delta {tone}">{delta}</div>
        </div>"""

    st.markdown(
        '<div class="ta-kpis">' +
        metric_card("💼", f"{market_label} LTP" if is_live_data else f"{market_label} last price", f"₹{price:,.2f}", data_label, "ta-up", status_text if is_live_data else data_label.split(" ·")[0]) +
        metric_card("📊", "Current Change", f"{change:+,.2f}" if change is not None else "—", "vs prior candle", "ta-up" if change and change > 0 else ("ta-down" if change and change < 0 else ""), "DELTA") +
        metric_card("🎯", "HMA 21", f"₹{hma:,.2f}" if hma is not None else "—", "Trend filter", "", "INDICATOR") +
        metric_card("🛡️", "Flow Delta", f"{flow:+,.0f}" if flow is not None else "—", "OHLCV volume pressure", "ta-up" if flow and flow > 0 else "", "ORDERFLOW") +
        '</div>',
        unsafe_allow_html=True
    )
else:
    with st.container(border=True):
        st.markdown("#### Start here — no live feed needed")
        st.caption(
            feed["no_price_message"]
            + " Everything below works right now with sample and historical data."
        )
        step_cols = st.columns(3)
        steps = [
            ("1", "Sample Backtest", "Run a ready-made strategy on sample data and see costs, drawdown and trade count.", "pages/05_Backtest.py", "📊 Open Backtest"),
            ("2", "Reality Check", "Stress-test the result for lookahead bias, costs and fragile assumptions.", "pages/06_Reality_check.py", "🛡️ Open Reality Check"),
            ("3", "Practice", "Rehearse the same rules with fake money before any real capital.", "pages/03_Practice_room.py", "🎯 Open Practice Room"),
        ]
        for col, (num, title, text, path, label) in zip(step_cols, steps):
            with col:
                st.markdown(
                    f'<div class="ta-step-num">{num}</div>'
                    f'<div class="ta-step-title">{title}</div>'
                    f'<div class="ta-step-text">{text}</div>',
                    unsafe_allow_html=True,
                )
                ui.page_link(path, label=label, use_container_width=True)

# ---------------------------------------------------------------------------
# 6. Chart & workflow on the left, actions & risk on the right.
# ---------------------------------------------------------------------------
col_left, col_right = st.columns([1.65, 1.0], gap="medium")

with col_left:
    with st.container(border=True):
        st.markdown(f"#### ↗ Market Curve · {market_label}")
        if not bars.empty:
            st.caption(f"{timeframe} min candles · last {window} candles · {data_label}")
            # Candlestick helper scales y to the visible data range (zero=False),
            # so the line is not squashed against a 0-based axis.
            ui.show_chart(charts.candlestick(analysis if not analysis.empty else bars,
                                            height=260, max_bars=window, volume=False,
                                            interval_minutes=timeframe))
            st.caption("Real candles, rescaled to the visible range. " + ("Live Upstox feed." if is_live_data else "Delayed free data — live ke liye Upstox token refresh karo (neeche steps)."))
        else:
            st.info(feed["chart_message"])
            ui.page_link("pages/05_Backtest.py", label="📊 Run a sample Backtest instead", use_container_width=False)

    st.markdown(f"""
    <div class="ta-card" id="workspace">
      <div class="ta-card-head">
        <h3>◷ &nbsp;Workflow</h3>
        <span>Paper workflow</span>
      </div>
      <div class="ta-pipeline">
        <div class="ta-row">
          <div class="ta-row-left">
            <span>Market Desk</span>
            <small>Market data display · feed {status_text.lower()}</small>
          </div>
          <span class="ta-badge-state {'connected' if status_text == 'LIVE' else 'safe'}">{status_text}</span>
        </div>
        <div class="ta-row">
          <div class="ta-row-left">
            <span>Backtest Engine</span>
            <small>Historical simulations with Indian market costs</small>
          </div>
          <span class="ta-badge-state ready">Ready</span>
        </div>
        <div class="ta-row">
          <div class="ta-row-left">
            <span>Reality Check</span>
            <small>Robustness and lookahead-bias checks</small>
          </div>
          <span class="ta-badge-state ready">Ready</span>
        </div>
        <div class="ta-row">
          <div class="ta-row-left">
            <span>Practice Trading</span>
            <small>Simulated capital · safe rehearsal mode</small>
          </div>
          <span class="ta-badge-state safe">Safe</span>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    with st.expander("🩺 Feed diagnostics (token nahi dikhta)"):
        if not token:
            st.caption("Token configured nahi hai — isliye delayed real data chal raha hai.")
        else:
            st.caption(
                f"Token: configured (value hidden) · Mode: {hub_status.get('mode', 'none')} · "
                f"Connected: {bool(hub_status.get('connected'))} · Ticks: {hub_status.get('ticks', 0)} · "
                f"History bars: {hub_status.get('history_bars', {})}"
            )
            if hub_status.get("error_hint"):
                st.caption("Wajah: " + hub_status["error_hint"])
            if hub_status.get("error_detail"):
                st.caption("Feed error: " + hub_status["error_detail"])
            if hub_status.get("history_error_detail"):
                st.caption("History error: " + hub_status["history_error_detail"])
            if not hub_status.get("error_detail") and not hub_status.get("connected"):
                st.caption("Abhi tak koi error nahi aaya — connect ho raha hai ya market closed hai (weekend par ticks nahi aate, delayed last-session chart dikhega).")
    with st.expander("🔑 Live data ke liye token refresh (roz 1 minute)"):
        st.markdown(
            "1. Upstox me **Analytics Token** banao (read-only, 1 saal valid — roz refresh nahi chahiye). "
            "Access token roz subah expire hota hai.\n"
            "2. Streamlit Cloud → is app ka **Manage app → Settings → Secrets** kholo.\n"
            "3. Wahan likho: `UPSTOX_ANALYTICS_TOKEN = \"tumhara-token\"` aur Save karo.\n"
            "4. App reboot ke baad status **LIVE** dikhega. Token kabhi chat ya GitHub me mat daalo.\n\n"
            "Token na ho ya expire ho toh chart delayed real data (Yahoo Finance) se chalega, "
            "label par DELAYED / LAST SESSION saaf likha rahega."
        )

with col_right:
    with st.container(border=True):
        st.markdown("#### ⚡ Quick Actions")
        qa = st.columns(2)
        quick_actions = [
            ("pages/05_Backtest.py", "📊 Backtest", "Sample or historical data"),
            ("pages/03_Practice_room.py", "🎯 Practice Room", "Fake money, zero risk"),
            ("pages/06_Reality_check.py", "🛡️ Reality Check", "Stress-test the edge"),
            ("pages/10_Strategy_Builder.py", "🧠 Strategy Builder", "Write measurable rules"),
        ]
        for idx, (path, label, desc) in enumerate(quick_actions):
            with qa[idx % 2]:
                ui.page_link(path, label=label, use_container_width=True)
                st.caption(desc)

    st.markdown("""
    <div class="ta-card">
      <div class="ta-card-head">
        <h3>🛡 Risk Controls</h3>
        <span class="ta-safe-tag">PAPER ONLY</span>
      </div>
      <div class="ta-list">
        <div class="ta-risk-item">
          <span><i>✓</i> No live orders</span>
          <small>Research &amp; paper only</small>
        </div>
        <div class="ta-risk-item">
          <span><i>✓</i> Execution costs</span>
          <small>Brokerage &amp; STT modeled</small>
        </div>
        <div class="ta-risk-item">
          <span><i>✓</i> Future-data checks</span>
          <small>Lookahead bias guarded</small>
        </div>
        <div class="ta-risk-item">
          <span><i>✓</i> Position limits</span>
          <small>Capital cap in sizing tools</small>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="ta-card">
      <div class="ta-card-head">
        <h3>▥ Market Status</h3>
        <span class="ta-safe-tag">{status_text}</span>
      </div>
      <div class="ta-pipeline">
        <div class="ta-row">
          <div class="ta-row-left">
            <span>{market_label}</span>
            <small>{feed["detail"]}</small>
          </div>
          <span class="ta-badge-state {'connected' if status_text == 'LIVE' else 'safe'}">● {status_text}</span>
        </div>
        <div class="ta-row">
          <div class="ta-row-left">
            <span>Execution</span>
            <small>Order router safety interlock</small>
          </div>
          <span class="ta-badge-state safe">● Locked</span>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

# Preserved Live Market Analysis workspace below
if token and not bars.empty:
    with st.expander("Live Market Deep Analysis Workspace", expanded=False):
        st.caption("Deep market analysis and candlestick engine with order-flow pressure estimation.")
        ui.show_chart(charts.candlestick(
            analysis, height=520, max_bars=window, volume=True, interval_minutes=timeframe,
            overlays={"HMA": "HMA"} if "HMA" in analysis else None,
        ))
        st.caption("OHLCV-derived order-flow pressure is a research proxy, not exchange-level aggressor-side data.")
        ui.show_chart(charts.order_flow_chart(analysis, height=190))

# Footer with real internal links (raw pages/*.py hrefs do not route in Streamlit)
st.divider()
foot_left, foot_links = st.columns([1.6, 1.0])
with foot_left:
    st.caption("📈 TradeALGO · Research and paper trading only. Not financial advice.")
with foot_links:
    fl = st.columns(3)
    with fl[0]:
        ui.page_link("pages/17_How_TradeALGO_Works.py", label="How It Works", use_container_width=False)
    with fl[1]:
        ui.page_link("pages/08_Feedback.py", label="Feedback", use_container_width=False)
    with fl[2]:
        ui.page_link("pages/21_Profile.py", label="Profile", use_container_width=False)


# Glass final override for the desk's own CSS. This block renders LAST, so
# it must carry the glass system itself -- the previous white-card version
# here silently repainted the hero / KPI / panel cards solid white over
# ui.GLASS_CSS. Keep glass + light text, no blue blob, phone stack.
st.markdown("""
<style>
.stApp{background:transparent !important}
.ta-hero::after{display:none !important;content:none !important}
.ta-hero,.ta-card,.ta-panel,.ta-kpi,[class*="ta-kpi"],.ta-topbar,
.ta-risk-item,.ta-safety-strip,.ta-pipeline{
 background:linear-gradient(150deg,rgba(23,32,51,.72),rgba(11,18,38,.62)) !important;
 -webkit-backdrop-filter:blur(14px) saturate(150%);backdrop-filter:blur(14px) saturate(150%);
 color:#F2F6FF !important;border-radius:18px !important;
 border:1px solid rgba(255,255,255,.16) !important;
 box-shadow:0 12px 34px rgba(0,0,0,.38),inset 0 1px 0 rgba(255,255,255,.14) !important}
.ta-hero .ta-hero-title,.ta-card *,.ta-panel *,.ta-kpi *{color:#F2F6FF !important}
.ta-hero .ta-hero-sub{color:#C3CFE3 !important}
.ta-hero .ta-kicker{background:rgba(59,130,246,.18) !important;
 border:1px solid rgba(59,130,246,.5) !important;color:#BFDBFE !important}
/* DESK STATUS panel inside the glass hero: deeper glass, light text. */
.ta-hero .ta-hud-card{background:rgba(7,11,24,.55) !important;
 border:1px solid rgba(255,255,255,.18) !important;color:#E8EEF7 !important;
 -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px)}
.ta-hero .ta-hud-title{color:#B9C6D8 !important}
.ta-hero .ta-hud-row span{color:#C3D0E0 !important}
.ta-hero .ta-hud-row b{color:#FFFFFF !important}
.ta-hero .ta-hud-row b.green{color:#20D9A0 !important}
.ta-hero .ta-hud-row b.blue{color:#7DD3FC !important}
.ta-hero .ta-mantra-text{color:#C3D0E0 !important}
.ta-hero .ta-mantra-em{color:#20D9A0 !important}
/* Hero buttons: gradient primary, glass secondary -- never dark on dark. */
.ta-hero .ta-btn.primary{background:linear-gradient(120deg,#2563EB,#14B8A6) !important;color:#FFFFFF !important}
.ta-hero .ta-btn.secondary{background:rgba(255,255,255,.10) !important;color:#FFFFFF !important;
 border:1px solid rgba(255,255,255,.35) !important;
 -webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px)}
.ta-hero .ta-btn.secondary:hover{background:rgba(255,255,255,.18) !important;color:#FFFFFF !important}
.block-container{padding-bottom:2.5rem !important}
/* Desk renders last: repeat the final-fix hides/labels so desk CSS can
   never resurrect a stale menu/back-to-top or darken expander labels. */
.st-key-top_menu,.st-key-desk_menu_button,.st-key-desk_top_menu,
.st-key-top_menu_drawer,.st-key-desk_menu_drawer,.st-key-mobile_menu_drawer,
[data-testid="stElementContainer"]:has(.ta-back-to-top),a.ta-back-to-top,.ta-back-to-top{
 display:none !important;visibility:hidden !important;pointer-events:none !important}
[data-testid="stExpander"] details>summary,[data-testid="stExpander"] summary *,
[data-testid="stExpander"] summary [data-testid="stMarkdownContainer"] p{
 color:#F2F6FF !important;fill:#F2F6FF !important;font-weight:700 !important;
 background:transparent !important}
@media (max-width:700px){
 .ta-hero,.ta-card,.ta-panel,.ta-kpi,[class*="ta-kpi"]{
  -webkit-backdrop-filter:blur(10px) saturate(140%);backdrop-filter:blur(10px) saturate(140%)}
 [data-testid="stHorizontalBlock"]{flex-direction:column !important}
 [data-testid="stColumn"]{width:100% !important;flex:1 1 100% !important;min-width:0 !important}
}
/* --- Sidebar visible final (19 Dec live desktop 1920) ---
   Streamlit >=1.48 renamed the collapsed toggle to
   stExpandSidebarButton; the old collapsedControl /
   stSidebarCollapsedControl selectors are dead, so the toggle was
   unstyled inside a pointer-events:none, height:0 header and
   invisible. A persisted collapsed state also beats
   initial_sidebar_state="expanded": Streamlit pushes the sidebar
   off-screen with a negative margin / transform. Desktop: sidebar
   is always visible at 260px whatever the persisted state says.
   Phone: native drawer, opened by a fixed 44px glass toggle. */
header[data-testid="stHeader"]{display:block !important;height:2.75rem !important;
 min-height:2.75rem !important;background:transparent !important;
 overflow:visible !important;pointer-events:none !important;z-index:100003 !important}
[data-testid="stExpandSidebarButton"],[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"]{
 display:flex !important;visibility:visible !important;opacity:1 !important;
 position:fixed !important;top:.55rem !important;left:.55rem !important;
 width:44px !important;height:44px !important;min-width:44px !important;
 min-height:44px !important;align-items:center !important;
 justify-content:center !important;z-index:100006 !important;
 pointer-events:auto !important;cursor:pointer !important;
 background:rgba(17,24,48,.88) !important;color:#FFFFFF !important;
 border:1px solid rgba(255,255,255,.35) !important;border-radius:12px !important;
 -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);
 box-shadow:0 8px 22px rgba(0,0,0,.4) !important}
[data-testid="stExpandSidebarButton"] button,[data-testid="stExpandSidebarButton"] svg,
[data-testid="collapsedControl"] button,[data-testid="collapsedControl"] svg,
[data-testid="stSidebarCollapsedControl"] button,
[data-testid="stSidebarCollapsedControl"] svg{
 color:#FFFFFF !important;fill:#FFFFFF !important;
 pointer-events:auto !important;cursor:pointer !important}
[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarCollapseButton"] button,
[data-testid="stSidebarCollapseButton"] svg{
 visibility:visible !important;opacity:1 !important;
 pointer-events:auto !important;color:#FFFFFF !important;fill:#FFFFFF !important}
@media (min-width:769px){
 section[data-testid="stSidebar"],[data-testid="stSidebar"]{
  display:block !important;visibility:visible !important;opacity:1 !important;
  transform:none !important;margin-left:0 !important;left:0 !important;
  width:260px !important;min-width:260px !important;max-width:260px !important;
  flex:0 0 260px !important}
 [data-testid="stSidebar"]>div:first-child{
  width:260px !important;min-width:260px !important;max-width:260px !important;
  transform:none !important;margin-left:0 !important;visibility:visible !important}
 [data-testid="stSidebarContent"],[data-testid="stSidebarUserContent"],
 [data-testid="stSidebarHeader"]{visibility:visible !important;opacity:1 !important}
 /* Sidebar is forced visible on desktop, so the expand toggle would
    only sit on top of the brand; it stays for phones (drawer). */
 [data-testid="stExpandSidebarButton"],[data-testid="collapsedControl"],
 [data-testid="stSidebarCollapsedControl"]{display:none !important}
}
@media (max-width:768px){
 [data-testid="stSidebar"][aria-expanded="true"]{
  transform:none !important;margin-left:0 !important;left:0 !important;
  width:min(86vw,320px) !important;min-width:min(86vw,320px) !important;
  max-width:min(86vw,320px) !important;visibility:visible !important;
  z-index:100001 !important}
 [data-testid="stSidebar"][aria-expanded="true"]>div:first-child{
  width:min(86vw,320px) !important;min-width:min(86vw,320px) !important;
  max-width:min(86vw,320px) !important;transform:none !important;
  margin-left:0 !important;visibility:visible !important}
 .st-key-utility_bar{margin-left:52px !important}
}

/* --- Sidebar collapse + top space final (19 Dec screenshot: huge empty
   space above the brand card; sidebar could not close on desktop
   because the force-visible layer pinned it open). Brand card now sits
   at the very top (native sidebar header/content top padding removed),
   and the native collapse/expand toggle works at every width: open =
   260px desktop / drawer phone, closed = slid out with the small glass
   expand toggle fixed top-left to reopen it. --- */
[data-testid="stSidebar"]>div:first-child{padding-top:0 !important;margin-top:0 !important}
[data-testid="stSidebarHeader"]{min-height:0 !important;height:auto !important;
 padding:8px 10px 0 !important;margin:0 !important}
[data-testid="stSidebarContent"]{padding-top:0 !important;margin-top:0 !important}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{
 padding:8px 14px 28px !important;margin-top:0 !important}
.ab-menu-head{margin-top:0 !important}
[data-testid="stSidebarCollapseButton"]{display:flex !important;
 width:36px !important;height:36px !important;min-width:36px !important;
 align-items:center !important;justify-content:center !important;
 background:rgba(255,255,255,.08) !important;border-radius:10px !important;
 border:1px solid rgba(255,255,255,.22) !important;cursor:pointer !important}
@media (min-width:769px){
 [data-testid="stSidebar"][aria-expanded="true"]{
  transform:none !important;margin-left:0 !important;left:0 !important;
  width:260px !important;min-width:260px !important;max-width:260px !important;
  flex:0 0 260px !important;visibility:visible !important;opacity:1 !important;
  transition:margin-left .25s ease !important}
 [data-testid="stSidebar"][aria-expanded="true"]>div:first-child{
  width:260px !important;min-width:260px !important;max-width:260px !important;
  transform:none !important;margin-left:0 !important;visibility:visible !important}
 [data-testid="stSidebar"][aria-expanded="false"]{
  transform:none !important;margin-left:-260px !important;
  width:260px !important;min-width:260px !important;max-width:260px !important;
  flex:0 0 260px !important;visibility:hidden !important;
  transition:margin-left .25s ease,visibility .25s !important}
 [data-testid="stSidebar"][aria-expanded="false"]>div:first-child{
  width:260px !important;min-width:260px !important;max-width:260px !important;
  transform:none !important;margin-left:0 !important}
 /* Expand toggle must show on desktop too once collapsed. */
 [data-testid="stExpandSidebarButton"],[data-testid="collapsedControl"],
 [data-testid="stSidebarCollapsedControl"]{display:flex !important}
}
@media (max-width:768px){
 [data-testid="stSidebar"][aria-expanded="false"]{
  transform:translateX(-110%) !important;margin-left:0 !important;
  visibility:hidden !important;transition:transform .25s ease,visibility .25s !important}
 [data-testid="stSidebar"][aria-expanded="true"]{
  transition:transform .25s ease !important}
 [data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding:8px 14px 32px !important}
}

/* --- Collapse button always visible final (19 Dec live: collapse button
   invisible even on hover). Streamlit's native collapse control is
   hover-only (opacity 0 until sidebar hover) and earlier layers only
   styled the wrapper, so it never showed. Pin it as a 40px glass
   button at the sidebar top-right whenever the sidebar is open, at
   every width; when closed, the expand toggle stays fixed top-left. */
[data-testid="stSidebar"][aria-expanded="true"] [data-testid="stSidebarHeader"]{
 display:flex !important;visibility:visible !important;opacity:1 !important;
 justify-content:flex-end !important;align-items:center !important;
 min-height:44px !important;overflow:visible !important;pointer-events:auto !important}
[data-testid="stSidebar"][aria-expanded="true"] [data-testid="stSidebarCollapseButton"]{
 display:flex !important;visibility:visible !important;opacity:1 !important;
 position:fixed !important;top:8px !important;left:208px !important;
 width:40px !important;height:40px !important;min-width:40px !important;
 min-height:40px !important;align-items:center !important;
 justify-content:center !important;z-index:100007 !important;
 pointer-events:auto !important;cursor:pointer !important;
 background:rgba(37,99,235,.55) !important;color:#FFFFFF !important;
 border:1px solid rgba(255,255,255,.45) !important;border-radius:11px !important;
 -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);
 box-shadow:0 8px 22px rgba(0,0,0,.45) !important}
[data-testid="stSidebar"][aria-expanded="true"] [data-testid="stSidebarCollapseButton"] button{
 display:flex !important;visibility:visible !important;opacity:1 !important;
 width:100% !important;height:100% !important;min-width:0 !important;
 min-height:0 !important;align-items:center !important;justify-content:center !important;
 pointer-events:auto !important;cursor:pointer !important;
 background:transparent !important;color:#FFFFFF !important;border:0 !important}
[data-testid="stSidebar"][aria-expanded="true"] [data-testid="stSidebarCollapseButton"] svg{
 display:block !important;visibility:visible !important;opacity:1 !important;
 width:20px !important;height:20px !important;
 color:#FFFFFF !important;fill:#FFFFFF !important;pointer-events:none !important}
[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarCollapseButton"]{
 display:none !important}
[data-testid="stExpandSidebarButton"],[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"]{
 display:flex !important;visibility:visible !important;opacity:1 !important;
 position:fixed !important;top:8px !important;left:8px !important;
 width:44px !important;height:44px !important;min-width:44px !important;
 min-height:44px !important;z-index:100007 !important;
 pointer-events:auto !important;cursor:pointer !important}
[data-testid="stExpandSidebarButton"] svg,[data-testid="collapsedControl"] svg,
[data-testid="stSidebarCollapsedControl"] svg{
 display:block !important;visibility:visible !important;opacity:1 !important;
 width:20px !important;height:20px !important;color:#FFFFFF !important;fill:#FFFFFF !important}
@media (max-width:768px){
 [data-testid="stSidebar"][aria-expanded="true"] [data-testid="stSidebarCollapseButton"]{
  left:calc(min(86vw,320px) - 52px) !important}
}
/* --- Radio/checkbox option cards final (19 Dec screenshot: Backtest
   strategy list was a confusing text wall -- no separation between
   options and the selected one was hard to spot). Every option is its
   own glass card: bold 16px title, lighter 14px description, clear
   gap, hover lift, and a blue border + glow on the selected card.
   Shared by every page (ui.GLASS_CSS renders last) and duplicated in
   the desk's final block, which renders after it there. */
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]{
 display:flex !important;flex-direction:column !important;gap:12px !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"],
[data-testid="stMain"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]{
 display:flex !important;align-items:flex-start !important;gap:12px !important;
 width:100% !important;box-sizing:border-box !important;margin:0 !important;
 padding:14px 16px !important;cursor:pointer !important;
 background:linear-gradient(150deg,rgba(23,32,51,.72),rgba(11,18,38,.62)) !important;
 -webkit-backdrop-filter:blur(14px) saturate(150%);backdrop-filter:blur(14px) saturate(150%);
 border:1px solid rgba(255,255,255,.16) !important;border-radius:16px !important;
 box-shadow:0 8px 24px rgba(0,0,0,.30),inset 0 1px 0 rgba(255,255,255,.12) !important;
 transition:border-color .15s ease,background .15s ease,transform .15s ease,box-shadow .15s ease !important}
[data-testid="stMain"] [data-testid="stCheckbox"]{margin-bottom:12px !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"]:hover,
[data-testid="stMain"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:hover{
 border-color:rgba(96,165,250,.65) !important;transform:translateY(-1px) !important;
 background:linear-gradient(150deg,rgba(30,45,74,.80),rgba(15,26,52,.70)) !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"]:has(input:checked),
[data-testid="stMain"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:checked){
 border-color:#3B82F6 !important;
 background:linear-gradient(150deg,rgba(37,99,235,.34),rgba(20,184,166,.16)) !important;
 box-shadow:0 0 0 1px #3B82F6,0 10px 28px rgba(37,99,235,.35),inset 0 1px 0 rgba(255,255,255,.18) !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"]:has(input:focus-visible),
[data-testid="stMain"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:focus-visible){
 outline:2px solid #60A5FA !important;outline-offset:2px !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"]:has(input:disabled),
[data-testid="stMain"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:disabled){
 opacity:.55 !important;cursor:not-allowed !important;transform:none !important}
[data-testid="stMain"] [data-testid="stRadio"] label div[data-testid="stMarkdownContainer"] p,
[data-testid="stMain"] [data-testid="stCheckbox"] label div[data-testid="stMarkdownContainer"] p{
 font-size:16px !important;font-weight:700 !important;line-height:1.35 !important;
 color:#FFFFFF !important;margin:0 !important}
[data-testid="stMain"] [data-testid="stRadio"] label div[data-testid="stRadioCaption"],
[data-testid="stMain"] [data-testid="stRadio"] label div[data-testid="stRadioCaption"] p,
[data-testid="stMain"] [data-testid="stCheckbox"] label div[data-testid="stCheckboxCaption"],
[data-testid="stMain"] [data-testid="stCheckbox"] label div[data-testid="stCheckboxCaption"] p{
 font-size:14px !important;font-weight:400 !important;line-height:1.5 !important;
 color:#C3CFE3 !important;margin:4px 0 0 !important}
@media (max-width:700px){
 [data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]{gap:10px !important}
 [data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"],
 [data-testid="stMain"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]{
  padding:12px 14px !important}
}
@media (prefers-reduced-motion:reduce){
 [data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"],
 [data-testid="stMain"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]{
  transition:none !important}
}
/* --- Component patterns final (19 Dec: Himanshu asked to study UI
   component sites and adapt the good patterns). Patterns adapted in
   plain CSS for Streamlit -- no React code copied: shadcn/ui (MIT)
   sidebar nav + pill tabs + KPI stat cards, Aceternity UI (free tier,
   personal/commercial use) card spotlight + glowing border + bento
   hover lift, Magic UI (MIT) magic-card radial glow + border beam
   accent. Kept light for phone: hover-only, reduced-motion safe. */
/* Spotlight / magic-card glow on cards */
[data-testid="stMain"] [data-testid="stMetric"],
[data-testid="stMain"] .ab-card,
[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"]{
 transition:transform .18s ease,border-color .18s ease,box-shadow .18s ease !important}
[data-testid="stMain"] [data-testid="stMetric"]:hover,
[data-testid="stMain"] .ab-card:hover,
[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"]:hover{
 transform:translateY(-2px) !important;border-color:rgba(96,165,250,.55) !important;
 background:
  radial-gradient(420px 180px at 50% -40px,rgba(59,130,246,.28),transparent 70%),
  linear-gradient(150deg,rgba(23,32,51,.78),rgba(11,18,38,.68)) !important;
 box-shadow:0 16px 38px rgba(0,0,0,.42),0 0 0 1px rgba(96,165,250,.25),inset 0 1px 0 rgba(255,255,255,.16) !important}
/* KPI stat cards (shadcn dashboard pattern): accent beam on top,
   small caps label, big tabular value */
[data-testid="stMain"] [data-testid="stMetric"]{
 border-top:2px solid rgba(59,130,246,.75) !important}
[data-testid="stMain"] [data-testid="stMetricValue"]{
 font-variant-numeric:tabular-nums !important;letter-spacing:-.01em !important}
[data-testid="stMain"] [data-testid="stMetricLabel"] p{
 text-transform:uppercase !important;letter-spacing:.06em !important;
 font-size:12px !important;font-weight:700 !important;color:#9FB3CC !important}
/* Pill tabs (shadcn Tabs pattern) */
[data-testid="stMain"] [data-testid="stTabs"] [data-baseweb="tab-list"]{
 display:inline-flex !important;gap:4px !important;padding:4px !important;
 border-radius:999px !important;border:1px solid rgba(255,255,255,.16) !important;
 background:rgba(11,18,38,.62) !important;
 -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px)}
[data-testid="stMain"] [data-testid="stTabs"] [data-baseweb="tab"]{
 border-radius:999px !important;padding:8px 16px !important;min-height:40px !important;
 color:#C3CFE3 !important;font-weight:600 !important;transition:all .15s ease !important}
[data-testid="stMain"] [data-testid="stTabs"] [data-baseweb="tab"]:hover{
 color:#FFFFFF !important;background:rgba(255,255,255,.08) !important}
[data-testid="stMain"] [data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"]{
 color:#FFFFFF !important;
 background:linear-gradient(120deg,#2563EB,#14B8A6) !important;
 box-shadow:0 6px 18px rgba(37,99,235,.40) !important}
[data-testid="stMain"] [data-testid="stTabs"] [data-baseweb="tab-highlight"],
[data-testid="stMain"] [data-testid="stTabs"] [data-baseweb="tab-border"]{
 display:none !important}
/* Sidebar nav (shadcn Sidebar pattern): rounded rows, hover slide,
   active row gradient pill */
[data-testid="stSidebar"] [data-testid="stPageLink"] a{
 border-radius:12px !important;transition:all .15s ease !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover{
 background:rgba(255,255,255,.08) !important;transform:translateX(2px) !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"]{
 background:linear-gradient(120deg,rgba(37,99,235,.55),rgba(20,184,166,.35)) !important;
 border:1px solid rgba(96,165,250,.55) !important;
 box-shadow:0 6px 18px rgba(37,99,235,.30) !important}
/* Custom sidebar toggle final (19 Dec live: native collapse button
   element hi nahi hai sidebar me -- config showSidebarNavigation=false
   + stSidebarNav display:none ke saath native chrome render nahi hota,
   isliye CSS pin karne se kuch nahi dikha). ui.setup() ab apna glass
   toggle button lagata hai; ye class sidebar ko band/kholti hai. */
html.ta-sidebar-closed [data-testid="stSidebar"]{
 margin-left:-260px !important;visibility:hidden !important;
 transition:margin-left .25s ease,visibility .25s !important}
html.ta-sidebar-closed [data-testid="stSidebar"]>div:first-child{
 visibility:hidden !important}
@media (max-width:768px){
 html.ta-sidebar-closed [data-testid="stSidebar"]{
  transform:translateX(-110%) !important;margin-left:0 !important}
}
[data-testid="stElementContainer"].st-key-algobot_sidebar_toggle{display:none !important}
#ta-sidebar-toggle{
 position:fixed !important;top:8px !important;left:208px !important;
 width:40px !important;height:40px !important;z-index:100008 !important;
 display:flex !important;align-items:center !important;justify-content:center !important;
 background:rgba(37,99,235,.55) !important;color:#FFFFFF !important;
 border:1px solid rgba(255,255,255,.45) !important;border-radius:11px !important;
 -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);
 box-shadow:0 8px 22px rgba(0,0,0,.45) !important;cursor:pointer !important;
 font-size:20px !important;font-weight:800 !important;line-height:1 !important;
 transition:left .25s ease,background .15s ease !important}
#ta-sidebar-toggle:hover{background:rgba(37,99,235,.80) !important}
html.ta-sidebar-closed #ta-sidebar-toggle{left:8px !important}
@media (max-width:768px){
 #ta-sidebar-toggle{left:calc(min(86vw,320px) - 52px) !important}
 html.ta-sidebar-closed #ta-sidebar-toggle{left:8px !important}
}
@media (prefers-reduced-motion:reduce){
 [data-testid="stMain"] [data-testid="stMetric"],
 [data-testid="stMain"] .ab-card,
 [data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"],
 [data-testid="stSidebar"] [data-testid="stPageLink"] a,
 #ta-sidebar-toggle{transition:none !important}
}
/* Tabs + selected cards + toggle final (20 Dec live PR #40: Step 1
   tabs wrapped 2+1 with unclear selected tab; strategy cards glass
   but selected card showed only the dot and HMA card was wider;
   sidebar toggle click did not close and covered the native button).
   Root causes: segmented buttons sit in wrapper divs, so flex on the
   button never sized the row; the selected-card rule matched only
   radiogroup>label while the card itself is the stRadioOption wrapper;
   toggle delegated clicks to hidden native chrome. */
.st-key-strategy_mode_tabs{width:100% !important;max-width:100% !important}
.st-key-strategy_mode_tabs [data-testid="stSegmentedControl"],
.st-key-strategy_mode_tabs [data-testid="stButtonGroup"],
.st-key-strategy_mode_tabs [data-testid="stSegmentedControl"]>div,
.st-key-strategy_mode_tabs [data-testid="stButtonGroup"]>div,
.st-key-strategy_mode_tabs div[role="group"]{
 display:flex !important;flex-wrap:nowrap !important;gap:10px !important;
 width:100% !important;max-width:100% !important;box-sizing:border-box !important}
.st-key-strategy_mode_tabs [data-testid="stSegmentedControl"]>div>*,
.st-key-strategy_mode_tabs [data-testid="stButtonGroup"]>div>*,
.st-key-strategy_mode_tabs div[role="group"]>*{
 flex:1 1 0 !important;min-width:0 !important;max-width:none !important}
.st-key-strategy_mode_tabs button{
 flex:1 1 0 !important;width:100% !important;min-width:0 !important;
 height:100% !important;white-space:normal !important}
.st-key-strategy_mode_tabs button p,
.st-key-strategy_mode_tabs button span{
 white-space:normal !important;overflow-wrap:break-word !important;
 text-align:center !important}
.st-key-strategy_mode_tabs button[aria-pressed="true"],
.st-key-strategy_mode_tabs button[aria-checked="true"],
.st-key-strategy_mode_tabs button[kind="primary"],
.st-key-strategy_mode_tabs button[data-testid="stBaseButton-segmented_controlActive"],
.st-key-strategy_mode_tabs button[data-testid$="segmented_controlActive"]{
 color:#FFFFFF !important;border:2px solid #60A5FA !important;
 background:linear-gradient(120deg,#2563EB,#14B8A6) !important;
 box-shadow:0 8px 22px rgba(37,99,235,.55),0 0 0 2px rgba(96,165,250,.65) !important}
.st-key-strategy_mode_tabs button[aria-pressed="true"] *,
.st-key-strategy_mode_tabs button[aria-checked="true"] *,
.st-key-strategy_mode_tabs button[kind="primary"] *,
.st-key-strategy_mode_tabs button[data-testid$="segmented_controlActive"] *{
 color:#FFFFFF !important;background:transparent !important}
@media (max-width:640px){
 .st-key-strategy_mode_tabs [data-testid="stSegmentedControl"]>div,
 .st-key-strategy_mode_tabs [data-testid="stButtonGroup"]>div,
 .st-key-strategy_mode_tabs div[role="group"]{flex-wrap:wrap !important}
 .st-key-strategy_mode_tabs [data-testid="stSegmentedControl"]>div>*,
 .st-key-strategy_mode_tabs [data-testid="stButtonGroup"]>div>*,
 .st-key-strategy_mode_tabs div[role="group"]>*{flex:1 1 100% !important}
}
[data-testid="stMain"] [data-testid="stRadio"],
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]{
 width:100% !important;max-width:100% !important;box-sizing:border-box !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]{
 align-items:stretch !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]>label,
[data-testid="stMain"] [data-testid="stRadio"] [data-testid="stRadioOption"],
[data-testid="stMain"] [data-testid="stCheckbox"]>label,
[data-testid="stMain"] [data-testid="stCheckbox"] [data-testid="stCheckboxOption"]{
 align-self:stretch !important;flex:0 0 auto !important;
 width:100% !important;max-width:100% !important;min-width:0 !important}
[data-testid="stMain"] [data-testid="stRadio"] [data-testid="stRadioOption"]>label,
[data-testid="stMain"] [data-testid="stCheckbox"] [data-testid="stCheckboxOption"]>label{
 display:flex !important;align-items:flex-start !important;gap:12px !important;
 width:100% !important;min-width:0 !important;box-sizing:border-box !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]>label:has(input[type="radio"]:checked),
[data-testid="stMain"] [data-testid="stRadio"] [data-testid="stRadioOption"]:has(input[type="radio"]:checked),
[data-testid="stMain"] [data-testid="stRadio"] [data-testid="stRadioOption"][aria-checked="true"],
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]>label[aria-checked="true"],
[data-testid="stMain"] [data-testid="stCheckbox"]>label:has(input[type="checkbox"]:checked),
[data-testid="stMain"] [data-testid="stCheckbox"] [data-testid="stCheckboxOption"]:has(input[type="checkbox"]:checked){
 border:2px solid #3B82F6 !important;
 background:linear-gradient(150deg,rgba(37,99,235,.42),rgba(20,184,166,.22)) !important;
 box-shadow:0 0 0 2px rgba(59,130,246,.75),0 12px 30px rgba(37,99,235,.45),
  inset 0 1px 0 rgba(255,255,255,.22) !important}
/* Toggle fresh-load final (20 Dec live PR #42: fresh load/reload
   home par button tiny clipped sliver, click nahi; dusre page theek).
   Button sidebar ke andar top-right hai (left:206), isliye is final
   rule me max z-index + poori geometry lock hai -- Desk ki late CSS
   layer z-index 100008 par gira kar sidebar se button dhak deti thi.
   Ye rule har layer me sabse aakhir me aati hai aur JS bhi inline
   !important pin karta hai, taaki fresh load par bhi poora 44px
   button dikhe aur clickable rahe. Closed: bahar top-left. */
#ta-sidebar-toggle{left:206px !important;top:10px !important;width:44px !important;height:44px !important;
 min-width:44px !important;min-height:44px !important;z-index:2147483000 !important;
 pointer-events:auto !important;visibility:visible !important;opacity:1 !important;
 transform:none !important;clip-path:none !important;margin:0 !important;padding:0 !important;
 box-sizing:border-box !important;overflow:visible !important;
 background:linear-gradient(135deg,#2563EB,#14B8A6) !important;border-radius:13px !important}
html.ta-sidebar-closed #ta-sidebar-toggle{left:10px !important;top:10px !important}
@media (max-width:768px){
 #ta-sidebar-toggle{left:calc(min(86vw,320px) - 54px) !important;top:10px !important}
 html.ta-sidebar-closed #ta-sidebar-toggle{left:10px !important;top:10px !important}
}
/* Sweep fixes final (20 Dec live 28-page sweep, 22 pass):
   Journal+Feedback form labels dark-on-dark, Feedback select text
   truncate, Agent Simulation table last column clipped, sidebar
   long labels pill overflow. Ye block sabse aakhir me hai taaki
   purani layers ise daba na sakein. Phone rules bhi saath. */
[data-testid="stMain"] [data-testid="stWidgetLabel"],
[data-testid="stMain"] [data-testid="stWidgetLabel"] p,
[data-testid="stMain"] [data-testid="stWidgetLabel"] label,
[data-testid="stMain"] label[data-testid="stWidgetLabel"],
[data-testid="stForm"] label,[data-testid="stForm"] [data-testid="stWidgetLabel"] p{
 color:#F2F6FF !important;opacity:1 !important;font-weight:600 !important}
[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"]>div{
 min-height:44px !important;height:auto !important;white-space:normal !important}
[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"] span,
[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"] div{
 white-space:normal !important;overflow:visible !important;text-overflow:clip !important;
 line-height:1.35 !important;color:#F2F6FF !important}
[data-testid="stDataFrame"],[data-testid="stTable"]{
 overflow-x:auto !important;max-width:100% !important}
[data-testid="stDataFrame"]>div{min-width:0 !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a{
 max-width:100% !important;box-sizing:border-box !important;overflow:hidden !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a p,
[data-testid="stSidebar"] [data-testid="stPageLink"] a span{
 white-space:normal !important;overflow-wrap:anywhere !important;
 text-overflow:clip !important;min-width:0 !important;line-height:1.3 !important}
@media (max-width:768px){
 [data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"]>div{min-height:48px !important}
 [data-testid="stDataFrame"]{font-size:13px !important}
}

/* Select/table clip final (20 Dec live recheck after PR #45: raw CSS
   gaya, labels pass, lekin Feedback select abhi bhi "Trading Desk
   (hon..." kata aur Agent table last column values kate).
   Jad: select teen narrow columns me tha aur baseweb value node par
   nowrap/ellipsis jeet raha tha; dataframe container par
   overflow-x:auto glide canvas ko kaat raha tha. Layout page par
   chauda kiya, yahan har select DOM variant par wrap force hai aur
   dataframe apna internal scroll khud sambhalega. */
[data-testid="stMain"] [data-testid="stSelectbox"]{min-width:0 !important}
[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"],
[data-testid="stMain"] [data-testid="stSelectbox"] [role="combobox"]{
 width:100% !important;min-width:0 !important;height:auto !important}
[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"]>div{
 height:auto !important;min-height:44px !important;flex-wrap:wrap !important;
 align-items:center !important;overflow:visible !important}
[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"] div,
[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"] span,
[data-testid="stMain"] [data-testid="stSelectbox"] [role="combobox"] div,
[data-testid="stMain"] [data-testid="stSelectbox"] [role="combobox"] span{
 white-space:normal !important;overflow:visible !important;
 text-overflow:clip !important;overflow-wrap:break-word !important;
 height:auto !important;max-height:none !important;line-height:1.35 !important}
[data-testid="stDataFrame"]{
 overflow-x:visible !important;max-width:100% !important;box-sizing:border-box !important}
[data-testid="stDataFrame"]>div{max-width:100% !important;min-width:0 !important;
 box-sizing:border-box !important}

/* Sidebar labels final (20 Dec testing: desktop par labels truncate).
   Link height auto, label poora wrap, ellipsis kabhi nahi. */
[data-testid="stSidebar"] [data-testid="stPageLink"] a{
 height:auto !important;min-height:46px !important;overflow:visible !important;
 align-items:flex-start !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a p,
[data-testid="stSidebar"] [data-testid="stPageLink"] a span{
 white-space:normal !important;overflow:visible !important;
 text-overflow:clip !important;overflow-wrap:break-word !important;
 word-break:normal !important;max-width:100% !important;height:auto !important;
 max-height:none !important;line-height:1.35 !important}
</style>
""", unsafe_allow_html=True)
