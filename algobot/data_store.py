"""Real market-data store for strategy training (phase 1).

Why this exists: the training loop was learning from synthetic worlds
because the repo kept no real history. Yahoo Finance only serves about
60 days of 5-minute bars, so every day we do not record is a day of
training data lost forever. This module appends real delayed NIFTY
5-minute bars and a daily option-chain snapshot (ATM +/- strikes:
premium + IV) to CSVs under audit_logs/, which the existing daily
audit workflow already commits. Over weeks this becomes the real
dataset the sandbox trains on -- including actual option premiums,
which no free source gives historically.

Paper/research only. Nothing here places an order. When an Upstox
analytics token is available, fetch_and_store_bars() is the one place
to swap Yahoo for Upstox historical candles (same CSV schema).
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd

BARS_PATH = Path("audit_logs/nifty_5m_history.csv")
CHAIN_PATH = Path("audit_logs/option_chain_snapshots.csv")
BAR_COLUMNS = ["open", "high", "low", "close", "volume"]


def merge_bars(existing: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    """Union of two bar frames; on duplicate timestamps the new bar wins."""
    frames = [f for f in (existing, new) if f is not None and not f.empty]
    if not frames:
        return pd.DataFrame(columns=BAR_COLUMNS)
    merged = pd.concat(frames)
    merged = merged[~merged.index.duplicated(keep="last")].sort_index()
    return merged[[c for c in BAR_COLUMNS if c in merged.columns]]


def load_bars(path: str | Path = BARS_PATH) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        return pd.DataFrame(columns=BAR_COLUMNS)
    df = pd.read_csv(path, parse_dates=["datetime"], index_col="datetime")
    return df.sort_index()


def append_bars(new: pd.DataFrame, path: str | Path = BARS_PATH) -> dict:
    """Append bars to the store; returns counts so callers can log honestly."""
    path = Path(path)
    existing = load_bars(path)
    merged = merge_bars(existing, new)
    path.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(path, index_label="datetime")
    return {
        "bars_before": int(len(existing)),
        "bars_after": int(len(merged)),
        "bars_added": int(len(merged) - len(existing)),
        "days": int(merged.index.normalize().nunique()) if len(merged) else 0,
        "first": str(merged.index.min()) if len(merged) else None,
        "last": str(merged.index.max()) if len(merged) else None,
    }


def fetch_and_store_bars(path: str | Path = BARS_PATH) -> dict:
    """Fetch real delayed NIFTY 5m bars (Yahoo, free) and append to store."""
    from .live_data import fetch_ohlc

    df = fetch_ohlc("^NSEI", "5m", "60d")
    info = append_bars(df, path)
    info["source"] = "Yahoo Finance ^NSEI 5m (delayed, real index prices)"
    return info


def snapshot_rows(calls: pd.DataFrame, puts: pd.DataFrame, expiry: str,
                  spot: float, strikes_each_side: int = 5,
                  ts: dt.datetime | None = None) -> pd.DataFrame:
    """ATM +/- N strikes from a chain snapshot, one tidy row per contract."""
    ts = ts or dt.datetime.now()
    atm = round(spot / 50.0) * 50.0
    wanted = {atm + 50.0 * i for i in range(-strikes_each_side,
                                             strikes_each_side + 1)}
    rows = []
    for kind, frame in (("CE", calls), ("PE", puts)):
        if frame is None or frame.empty or "strike" not in frame.columns:
            continue
        for _, r in frame.iterrows():
            strike = float(r["strike"])
            if strike not in wanted:
                continue
            rows.append({
                "snapshot_ts": ts.isoformat(timespec="seconds"),
                "expiry": expiry,
                "spot": spot,
                "kind": kind,
                "strike": strike,
                "last_price": r.get("lastPrice"),
                "bid": r.get("bid"),
                "ask": r.get("ask"),
                "implied_volatility": r.get("impliedVolatility"),
                "open_interest": r.get("openInterest"),
                "volume": r.get("volume"),
            })
    return pd.DataFrame(rows)


def append_snapshot(rows: pd.DataFrame, path: str | Path = CHAIN_PATH) -> int:
    if rows.empty:
        return 0
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows.to_csv(path, mode="a", header=not path.exists(), index=False)
    return int(len(rows))


def fetch_and_record_option_chain(spot: float | None = None,
                                  path: str | Path = CHAIN_PATH) -> dict:
    """Record today's real option-chain snapshot (ATM +/- 5 strikes).

    Yahoo's ^NSEI chain is delayed and sometimes empty; callers should
    treat failure as "no snapshot today", never invent premiums.
    """
    from .live_data import fetch_ohlc, fetch_option_chain_snapshot

    if spot is None:
        bars = fetch_ohlc("^NSEI", "5m", "5d")
        spot = float(bars["close"].iloc[-1])
    calls, puts, expiry = fetch_option_chain_snapshot("^NSEI")
    rows = snapshot_rows(calls, puts, expiry, spot)
    added = append_snapshot(rows, path)
    return {"spot": spot, "expiry": expiry, "rows_added": added}
