import pytest

from algobot.live_data import INTERVALS, MARKETS, LiveDataError, fetch_ohlc


def test_markets_and_intervals_are_well_formed():
    assert "Nifty 50" in MARKETS and MARKETS["Nifty 50"] == "^NSEI"
    assert "Sensex" in MARKETS and MARKETS["Sensex"] == "^BSESN"
    for label, (interval, period) in INTERVALS.items():
        assert interval and period, label


def test_fetch_ohlc_raises_live_data_error_without_yfinance(monkeypatch):
    import builtins
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "yfinance":
            raise ImportError("no yfinance in this test env")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    with pytest.raises(LiveDataError, match="yfinance is not installed"):
        fetch_ohlc("^NSEI", "5m", "5d")


def test_delayed_label_is_honest_about_last_session():
    import pandas as pd
    from algobot.live_data import delayed_label
    # Saturday noon, Friday close -> LAST SESSION, never LIVE
    label = delayed_label(pd.Timestamp("2026-12-18 15:29"),
                          now=pd.Timestamp("2026-12-19 12:00"))
    assert label.startswith("LAST SESSION")
    assert "Yahoo Finance" in label and "18 Dec 2026 15:29" in label
    # Same session, market open -> DELAYED
    label2 = delayed_label(pd.Timestamp("2026-12-18 11:00"),
                           now=pd.Timestamp("2026-12-18 11:20"))
    assert label2.startswith("DELAYED")


def test_fetch_delayed_chart_returns_latest_session_only(monkeypatch):
    import pandas as pd
    import algobot.live_data as live_data
    idx = pd.DatetimeIndex(["2026-12-17 15:29", "2026-12-18 09:15", "2026-12-18 15:29"])
    df = pd.DataFrame({"open": [1, 2, 3], "high": [1, 2, 3], "low": [1, 2, 3],
                       "close": [1.0, 2.0, 3.0], "volume": [0, 0, 0]}, index=idx)
    monkeypatch.setattr(live_data, "fetch_ohlc", lambda *a, **k: df)
    out, as_of = live_data.fetch_delayed_chart("Nifty 50", 1, 240)
    assert len(out) == 2 and str(as_of) == "2026-12-18 15:29:00"


def test_live_label_never_live_when_market_closed_or_stale():
    import pandas as pd
    from algobot.live_data import live_label
    # Saturday, Friday tick -> LAST SESSION, never LIVE
    label = live_label(pd.Timestamp("2026-12-18 15:39"),
                       now=pd.Timestamp("2026-12-19 06:00"))
    assert label.startswith("LAST SESSION") and "market closed" in label
    # Market open, fresh tick -> LIVE
    assert live_label(pd.Timestamp("2026-12-18 11:00"),
                      now=pd.Timestamp("2026-12-18 11:03")).startswith("LIVE")
    # Market open, stale tick -> DELAYED
    assert live_label(pd.Timestamp("2026-12-18 11:00"),
                      now=pd.Timestamp("2026-12-18 11:20")).startswith("DELAYED")
    # After close same day -> LAST SESSION
    assert live_label(pd.Timestamp("2026-12-18 15:29"),
                      now=pd.Timestamp("2026-12-18 18:00")).startswith("LAST SESSION")


def test_trim_post_close_bars_drops_flat_padding_and_drop_artefact(monkeypatch):
    import pandas as pd
    import algobot.live_data as live_data
    # Friday session: real bars to 15:29, then the feed's flat 15:30-15:38
    # padding at 25,808.05 and the spurious 15:39 drop artefact.
    idx = pd.DatetimeIndex(
        ["2026-12-18 15:27", "2026-12-18 15:28", "2026-12-18 15:29"]
        + [f"2026-12-18 15:{m}" for m in range(30, 39)]
        + ["2026-12-18 15:39"]
    )
    closes = [25801.0, 25805.5, 25808.05] + [25808.05] * 9 + [25720.0]
    df = pd.DataFrame({"open": closes, "high": closes, "low": closes,
                       "close": closes, "volume": [0] * len(closes)}, index=idx)
    trimmed = live_data.trim_post_close_bars(df)
    assert len(trimmed) == 3
    assert str(trimmed.index[-1]) == "2026-12-18 15:29:00"
    assert trimmed["close"].iloc[-1] == 25808.05
    # fetch_delayed_chart applies the same trim, so as_of is the real close.
    monkeypatch.setattr(live_data, "fetch_ohlc", lambda *a, **k: df)
    out, as_of = live_data.fetch_delayed_chart("Nifty 50", 1, 240)
    assert len(out) == 3 and str(as_of) == "2026-12-18 15:29:00"
