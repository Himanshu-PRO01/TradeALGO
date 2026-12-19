"""Daily real-data recording: NIFTY 5m bars + option-chain snapshot.

Run by the daily audit cycle (run_90day_logger.py) and safe to run by
hand. Appends to audit_logs/nifty_5m_history.csv and
audit_logs/option_chain_snapshots.csv, which the audit workflow
commits. Yahoo only keeps ~60 days of 5m bars and no option premium
history at all -- recording daily is how the training set grows.

Usage: python scripts/record_market_data.py
Fail-soft per source; exit code is 0 if bars were recorded.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from algobot.data_store import fetch_and_record_option_chain, fetch_and_store_bars


def main() -> int:
    bars_ok = False
    try:
        info = fetch_and_store_bars()
        print(f"NIFTY 5m bars: +{info['bars_added']} new, "
              f"{info['bars_after']} total, {info['days']} days "
              f"({info['first']} .. {info['last']}) [{info['source']}]")
        bars_ok = True
    except Exception as exc:
        print(f"NIFTY 5m bars: FAILED ({exc})")
    try:
        chain = fetch_and_record_option_chain()
        print(f"Option chain snapshot: +{chain['rows_added']} rows, "
              f"expiry {chain['expiry']}, spot {chain['spot']:.2f}")
    except Exception as exc:
        print(f"Option chain snapshot: skipped ({exc})")
    return 0 if bars_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
