"""Run the NIFTY Rs 10k defined-risk spread backtest and print the numbers.

Usage: python scripts/backtest_nifty_spread.py [csv_path]
Default data is qa/realistic_nifty_5min.csv -- realistic but FAKE data, so
the result only checks the rules and risk discipline, not profitability.
Paper/backtest only; live execution is locked in this repo.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from algobot.data import load_csv
from algobot.nifty_spread import backtest_nifty_spread, load_spread_config


def main() -> int:
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "qa/realistic_nifty_5min.csv"
    cfg = load_spread_config("configs/nifty_10k_defined_risk.yaml")
    result = backtest_nifty_spread(load_csv(csv_path), cfg)
    print(f"Data: {csv_path} (label it honestly: bundled qa data is fake)")
    for key, value in result["summary"].items():
        print(f"{key}: {value}")
    if not result["trades"].empty:
        print(result["trades"].to_string(index=False))
    print("Paper/backtest only. No profit guarantee. Do not trade live on this.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
