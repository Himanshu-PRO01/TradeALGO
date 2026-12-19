"""Run the NIFTY Rs 10k defined-risk spread on REAL NIFTY data, fake money.

Usage:
  python scripts/backtest_nifty_spread.py            # real Yahoo ^NSEI 5m, 60d
  python scripts/backtest_nifty_spread.py your.csv   # your own real 5-min CSV

Data source: Yahoo Finance ^NSEI via algobot.live_data (free, 15-20 min
delayed, index volume is zero). Option prices are Black-Scholes estimates
at the configured IV -- Yahoo has no NSE options history. Paper/backtest
only; live execution is locked, no broker/Groww order is placed.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from algobot.data import load_csv
from algobot.nifty_spread import load_spread_config, paper_run


def main() -> int:
    cfg = load_spread_config("configs/nifty_10k_defined_risk.yaml")
    if len(sys.argv) > 1:
        df = load_csv(sys.argv[1])
        source = sys.argv[1]
    else:
        from algobot.live_data import fetch_ohlc
        df = fetch_ohlc("^NSEI", "5m", "60d")
        source = "Yahoo Finance ^NSEI 5m (delayed, real index prices)"
    print(f"Data: {source}")
    print(f"Period: {df.index.min()} to {df.index.max()} "
          f"({len(df)} bars, {df.index.normalize().nunique()} days)")
    result = paper_run(df, cfg)
    for key, value in result["summary"].items():
        print(f"{key}: {value}")
    print(f"Journal: {result['journal_added']} simulated trades logged, "
          f"summary {result['journal_summary']}")
    if not result["daily_pnl"].empty:
        print(result["daily_pnl"].to_string(index=False))
    print("Fake money only. No profit guarantee. Do not trade live on this.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
