"""Guard: post-15:30 padded flat tail + spurious drop never reach the chart.

Live PR #48: banner honest, but flat 15:30-15:38 candles and the 15:39
spurious drop still showed. Root cause: chart trim only removed trailing
flat zero-volume bars; the non-flat 15:39 bar stopped the loop. Fix trims
by session time on the actual snapshot path (live_market) and in charts.
"""
import pandas as pd

from algobot.charts import trim_post_close_bars as chart_trim
from algobot.live_market import LiveMarketHub, trim_post_close_bars


def _padded():
    idx = pd.date_range("2026-12-18 15:27", periods=13, freq="1min")
    rows = []
    for i, ts in enumerate(idx):
        if ts.strftime("%H:%M") < "15:30":
            rows.append((25800 + i, 25810 + i, 25795 + i, 25808.05, 100))
        elif ts.strftime("%H:%M") == "15:39":
            rows.append((25808.05, 25808.05, 25728.55, 25728.55, 0))
        else:
            rows.append((25808.05,) * 4 + (0,))
    return pd.DataFrame(rows, index=idx, columns=["open", "high", "low", "close", "volume"])


def test_trim_removes_flat_tail_and_spurious_drop():
    for trim in (trim_post_close_bars, chart_trim):
        out = trim(_padded())
        assert out.index[-1].strftime("%H:%M") == "15:29"
        assert len(out) == 3


def test_snapshot_path_trims_post_close():
    hub = LiveMarketHub("test-token")
    key = "NSE_INDEX|Nifty 50"
    df = _padded().reset_index(names="datetime")
    hub._official_bars[key].extend(df.to_dict("records"))
    snap = hub.snapshot(key, max_bars=240, allow_live_fallback=True)
    assert snap.index[-1].strftime("%H:%M") == "15:29"


def test_daily_bars_untouched():
    idx = pd.date_range("2026-12-14", periods=5, freq="1D")
    df = pd.DataFrame({"open": 1, "high": 2, "low": 1, "close": 2, "volume": 10}, index=idx)
    assert len(trim_post_close_bars(df)) == 5
    assert len(chart_trim(df)) == 5
