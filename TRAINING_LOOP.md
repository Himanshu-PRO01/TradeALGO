# Training Loop — Phase 1 (real data, honest gates)

Goal: NIFTY options intraday, capital Rs 10,000, 1 trade/day, expiry
day no-trade, Rs 300 daily loss cap, Rs 200 profit-stop (lock the day,
do not chase). Rs 200-300/day is a profit-stop, not a promise: on
Rs 10,000 that is 2-3% a day, which no honest system can guarantee.
The loop's job is positive expectancy after charges with the loss
cap intact. Paper/backtest only; live execution stays locked.

## What phase 1 built

- **Data store** (`algobot/data_store.py`, `scripts/record_market_data.py`):
  real delayed NIFTY 5m bars appended daily to
  `audit_logs/nifty_5m_history.csv` (seeded with 4,498 bars,
  22 Sep-18 Dec 2026), plus a daily option-chain snapshot
  (ATM +/- 5 strikes, premium + IV) to
  `audit_logs/option_chain_snapshots.csv`. Recording is hooked into
  the daily audit cycle (`run_90day_logger.py`), fail-soft, and the
  existing workflow already commits `audit_logs/*.csv`.
  Limitation, stated plainly: Yahoo returns no option expiries for
  ^NSEI, so the snapshot currently records nothing; the code is ready
  for an Upstox analytics token (option chain + years of historical
  candles) the day one is added. Premiums are never invented.
- **Goal-shaped score** (`algobot/training.py`): net expectancy per
  trading day after charges minus 0.5 x |max drawdown| / days.
  Hard reject: worst day below -Rs 300, fewer than 30 trades,
  more than 1 trade in a day, or non-positive net expectancy.
- **Walk-forward validation**: anchored expanding-train windows
  (train 10 days, test 5, step 5). Candidates rank only on test
  windows. The final 20% of days is a sealed holdout, opened exactly
  once and only for a candidate that passes every gate. This fixes
  the old sandbox leak where the same holdout was reused for
  selection every generation.
- **Bounded search**: signal family (strong_day / orb_breakout /
  trend_pullback), naked vs spread, strong-day threshold, entry
  window, stop/target in rupees, EMA separation. Champion v2 is
  candidate #0. Every candidate is logged to
  `audit_logs/training_experiments.csv` so the trial count is honest.

Run it: `python scripts/train_strategy.py --candidates 120`

## First real run (19 Dec 2026)

Real Yahoo ^NSEI 5m, 22 Sep-18 Dec 2026, 60 trading days. Option
values are Black-Scholes estimates at 14% IV (no free premium
history exists). 7 walk-forward windows, 35 test days per candidate,
sealed holdout 3-18 Dec (12 days).

| | Net (WF test) | Trades | Win | Worst day | Charges |
|---|---|---|---|---|---|
| Champion v2 | -Rs 101 | 12 | 41.7% | -Rs 296 | Rs 741 |
| Best exploratory (#85 orb_breakout naked) | -Rs 19 | 14 | 42.9% | -Rs 296 | Rs 879 |

**120 candidates tried, 0 passed, every single one net-negative on
walk-forward test windows.** The Rs 300 cap held for all of them
(worst day -Rs 296), so risk discipline works; the signal edge does
not exist in this search space on this data. No candidate reached
30 trades either -- 35 test days at 1 trade/day with trend filters
cannot produce 30 trades, which is exactly why the data store and
an Upstox history backfill matter.

Because nothing passed, **the sealed holdout was not opened.** There
is no winner and no proven edge. Champion v2 stays on paper only.

## Next phases

1. Upstox analytics token: backfill years of 5m candles + real
   option-chain snapshots daily. More days = 30+ trade evidence.
2. Weekly challenger runs against the paper champion; promotion only
   after walk-forward + 20 paper trades beating the champion.
3. Lessons from the paper record (fee drag, stop-out rate) become
   search-space constraints, closing the feedback loop.
