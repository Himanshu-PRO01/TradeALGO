"""Delayed market data for the Live Markets page.

Uses Yahoo Finance via `yfinance`. This is FREE data that is typically
15-20 minutes delayed for NSE/BSE indices -- it is NOT a live tick feed and
is completely separate from the Upstox Sandbox page (which only tests order
placement, never prices). Nothing in this module places an order or talks
to a broker; it only reads prices to draw a chart.
"""
from __future__ import annotations

import pandas as pd

MARKETS: dict[str, str] = {
    "Nifty 50": "^NSEI",
    "Bank Nifty": "^NSEBANK",
    "Sensex": "^BSESN",
    "Reliance": "RELIANCE.NS",
    "HDFC Bank": "HDFCBANK.NS",
    "ICICI Bank": "ICICIBANK.NS",
    "Maruti Suzuki": "MARUTI.NS",
    "M&M": "M&M.NS",
    "TCS": "TCS.NS",
    "Infosys": "INFY.NS",
    "Nifty IT": "^CNXIT",
    "India VIX": "^INDIAVIX",
    "USD/INR": "INR=X",
}


# label -> (yfinance interval, yfinance period). Yahoo limits how far back
# intraday intervals go (1m: ~7 days, 5m/15m: ~60 days), hence the periods.
INTERVALS: dict[str, tuple[str, str]] = {
    "1 minute (scalping)": ("1m", "5d"),
    "5 minutes (intraday)": ("5m", "1mo"),
    "15 minutes": ("15m", "60d"),
    "1 hour": ("60m", "6mo"),
    "1 day": ("1d", "2y"),
}


class LiveDataError(RuntimeError):
    """Market data could not be fetched."""


def fetch_ohlc(ticker: str, interval: str, period: str) -> pd.DataFrame:
    """OHLCV bars for `ticker` at `interval` over `period`, via Yahoo Finance."""
    try:
        import yfinance as yf
    except ImportError as exc:
        raise LiveDataError(
            "yfinance is not installed. Redeploy after adding yfinance to requirements.txt."
        ) from exc
    try:
        df = yf.download(ticker, interval=interval, period=period, progress=False, auto_adjust=False, timeout=15)
        if (df is None or df.empty) and period not in ("5d", "1d"):
            df = yf.download(ticker, interval=interval, period="5d", progress=False, auto_adjust=False, timeout=15)
    except Exception as exc:
        raise LiveDataError(f"Could not fetch data for {ticker}: {exc}") from exc
    if df is None or df.empty:
        raise LiveDataError(
            f"No data returned for {ticker}. Markets may be closed, or Yahoo Finance has no "
            "data for this symbol/interval right now."
        )
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0] for c in df.columns]
    df = df.rename(columns=str.lower)
    df.index.name = "datetime"
    if getattr(df.index, "tz", None) is not None:
        df.index = df.index.tz_convert("Asia/Kolkata").tz_localize(None)
    keep = [c for c in ("open", "high", "low", "close", "volume") if c in df.columns]
    df = df[keep].astype(float)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df = df.dropna(subset=[c for c in ("open", "high", "low", "close") if c in df.columns])
    if df.empty:
        raise LiveDataError(f"No usable price bars returned for {ticker}.")
    return df


# Trading Desk instrument labels -> Yahoo tickers (same free delayed source
# the Live Markets / Practice pages already use; no paid API, no fake data).
DESK_TICKERS: dict[str, str] = {
    "Nifty 50": "^NSEI",
    "Nifty Bank": "^NSEBANK",
    "Bank Nifty": "^NSEBANK",
    "Sensex": "^BSESN",
    "India VIX": "^INDIAVIX",
}


def delayed_label(as_of, now=None) -> str:
    """Uniform honest label for delayed real data on every page.

    Same-session delayed bars read DELAYED; anything older (weekend,
    holiday, after close) reads LAST SESSION. Never LIVE.
    """
    import pandas as _pd

    ts = _pd.Timestamp(as_of)
    if now is None:
        now = _pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None)
    now = _pd.Timestamp(now)
    stamp = ts.strftime("%d %b %Y %H:%M IST")
    in_session = (
        ts.normalize() == now.normalize()
        and now.weekday() < 5
        and (9, 15) <= (now.hour, now.minute) <= (15, 30)
    )
    kind = "DELAYED" if in_session else "LAST SESSION"
    return f"{kind} · Yahoo Finance (free, delayed) · as of {stamp}"


def market_is_open(now=None) -> bool:
    """NSE cash session: Mon-Fri 09:15-15:30 IST (holidays not modelled)."""
    import pandas as _pd

    if now is None:
        now = _pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None)
    now = _pd.Timestamp(now)
    if now.tzinfo is not None:
        now = now.tz_convert("Asia/Kolkata").tz_localize(None)
    return now.weekday() < 5 and (9, 15) <= (now.hour, now.minute) <= (15, 30)


def live_label(as_of, now=None, max_age_minutes: float = 5) -> str:
    """Honest Upstox label: LIVE only for a fresh tick in an open market.

    A connected hub on a Saturday (or with a stale last tick) must never
    read LIVE — it is last-session data. Market open but tick older than
    ``max_age_minutes`` reads DELAYED.
    """
    import pandas as _pd

    ts = _pd.Timestamp(as_of)
    if ts.tzinfo is not None:
        ts = ts.tz_convert("Asia/Kolkata").tz_localize(None)
    if now is None:
        now = _pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None)
    now = _pd.Timestamp(now)
    if now.tzinfo is not None:
        now = now.tz_convert("Asia/Kolkata").tz_localize(None)
    stamp = ts.strftime("%d %b %Y %H:%M IST")
    age_minutes = (now - ts).total_seconds() / 60
    fresh = -1 <= age_minutes <= max_age_minutes and ts.normalize() == now.normalize()
    if market_is_open(now) and fresh:
        return f"LIVE · Upstox · as of {ts.strftime('%d %b %Y %H:%M:%S IST')}"
    if market_is_open(now):
        return f"DELAYED · Upstox · as of {stamp}"
    return f"LAST SESSION · Upstox · market closed · as of {stamp}"


def trim_post_close_bars(df: pd.DataFrame) -> pd.DataFrame:
    """Drop intraday candles starting at/after the 15:30 IST close.

    Yahoo/Upstox feeds pad the close with flat 15:30-15:38 candles and a
    spurious 15:39 drop bar. Those are not real trading: they flatten the
    chart tail, fake a later "as of" time, and can make last-session data
    look fresh. Bars are timestamped by start time, so the last real
    1-minute bar starts 15:29 and anything >= 15:30 goes. Daily bars
    (midnight stamps) are unaffected.
    """
    if df is None or df.empty:
        return df
    idx = pd.DatetimeIndex(df.index)
    if idx.tz is not None:
        idx = idx.tz_convert("Asia/Kolkata").tz_localize(None)
    return df.loc[(idx.hour * 60 + idx.minute) < (15 * 60 + 30)]


def fetch_delayed_chart(label: str, interval_minutes: int = 1, window: int = 240):
    """Real delayed bars for the latest session only (weekend-safe).

    Returns (df, as_of). Raises LiveDataError when Yahoo has nothing.
    """
    ticker = DESK_TICKERS.get(label, MARKETS.get(label, "^NSEI"))
    interval_minutes = max(1, int(interval_minutes))
    if interval_minutes <= 1:
        df = fetch_ohlc(ticker, "1m", "5d")
    else:
        df = fetch_ohlc(ticker, "5m", "1mo")
        if interval_minutes != 5:
            df = df.resample(f"{interval_minutes}min", origin="start_day").agg(
                open=("open", "first"), high=("high", "max"), low=("low", "min"),
                close=("close", "last"),
                volume=("volume", "sum") if "volume" in df.columns else ("close", "size"),
            ).dropna(subset=["open", "high", "low", "close"])
    df = trim_post_close_bars(df)
    if df.empty:
        raise LiveDataError(f"No delayed bars available for {label}.")
    latest_date = df.index.normalize().max()
    df = df.loc[df.index.normalize() == latest_date].tail(max(10, int(window)))
    if df.empty:
        raise LiveDataError(f"No delayed bars available for {label}.")
    return df, df.index[-1]


def fetch_option_chain_snapshot(ticker: str = "^NSEI"):
    """Real delayed option-chain snapshot from Yahoo (nearest expiry).

    Snapshot only -- free sources do not give historical option premiums,
    so this must never be presented as a backtest series.
    Returns (calls_df, puts_df, expiry_str).
    """
    try:
        import yfinance as yf
    except ImportError as exc:
        raise LiveDataError("yfinance is not installed.") from exc
    try:
        tk = yf.Ticker(ticker)
        expiries = list(getattr(tk, "options", []) or [])
        if not expiries:
            raise LiveDataError(f"No option expiries returned for {ticker}.")
        chain = tk.option_chain(expiries[0])
        calls, puts = chain.calls, chain.puts
    except LiveDataError:
        raise
    except Exception as exc:
        raise LiveDataError(f"Could not fetch option chain for {ticker}: {exc}") from exc
    if calls is None or puts is None or (calls.empty and puts.empty):
        raise LiveDataError(f"Empty option chain returned for {ticker}.")
    return calls, puts, str(expiries[0])
