"""Phase-1 training run on REAL NIFTY data. Paper/backtest only.

Usage:
  python scripts/train_strategy.py              # stored bars, else Yahoo 60d
  python scripts/train_strategy.py --candidates 200 --seed 7

Search ranks candidates on anchored walk-forward test windows only.
The final 20% of days stays sealed unless a candidate passes every
gate (worst day inside Rs 300, >= 30 trades, <= 1 trade/day, positive
net expectancy after charges). Every candidate is logged to
audit_logs/training_experiments.csv. No profit guarantee; a negative
result is reported as negative.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from algobot.data_store import fetch_and_store_bars, load_bars
from algobot.training import run_training


def _fmt(row: dict) -> str:
    return (f"net Rs {row['net_pnl']:.0f} | trades {row['trades']} | "
            f"win {row['win_rate_pct']}% | worst day Rs {row['worst_day']} | "
            f"maxDD Rs {row['max_drawdown']:.0f} | charges Rs {row['total_charges']:.0f} | "
            f"expectancy/day Rs {row['expectancy_per_day']} | score {row['score']}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", type=int, default=120)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    df = load_bars()
    if df.empty or df.index.normalize().nunique() < 30:
        print("Stored history thin; fetching real Yahoo ^NSEI 5m (60d) ...")
        info = fetch_and_store_bars()
        print(f"Bars: {info['bars_after']} over {info['days']} days "
              f"({info['first']} .. {info['last']})")
        df = load_bars()
    days = sorted(set(df.index.date))
    print(f"Data: real NIFTY 5m, {days[0]} .. {days[-1]}, "
          f"{len(days)} trading days, {len(df)} bars. "
          f"Option values are Black-Scholes estimates (no free premium history).")

    result = run_training(df, n_candidates=args.candidates, seed=args.seed)
    print(f"Walk-forward: {result['windows']} windows, "
          f"{result['test_days_per_candidate']} test days/candidate; "
          f"sealed holdout {result['holdout_days']} days "
          f"{result['holdout_range'][0]} .. {result['holdout_range'][1]}")
    print(f"Candidates tried: {result['candidates_tried']}, "
          f"passed all gates: {result['candidates_passed']}")
    print(f"Champion v2 (walk-forward): {_fmt(result['champion_walk_forward'])}")
    best = result["best_exploratory"]
    print(f"Best exploratory #{int(best['candidate'])} "
          f"({best['signal_mode']}, naked={best['naked']}, "
          f"stop Rs {best['stop_rupees']:.0f}/target Rs {best['target_rupees']:.0f}, "
          f"entry {best['entry_start']}-{best['entry_end']}): {_fmt(best)}")
    if best["reject_reasons"]:
        print(f"  gates failed: {best['reject_reasons']}")
    if result["winner"] is None:
        print("Winner: NONE. No candidate passed every gate, so the sealed "
              "holdout was NOT opened. This is not a proven edge; keep "
              "paper trading and keep recording real data daily.")
    else:
        print(f"Winner: candidate #{int(result['winner']['candidate'])}")
        print(f"Sealed holdout result: {_fmt(result['holdout_result'])}")
    print("Paper/backtest only. No profit guarantee. Do not trade live on this.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
