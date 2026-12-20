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

## Big run (19 Dec 2026 evening) + Rs 1,000 capital reality

Expanded search space (more thresholds, entry windows, ORB minutes,
spread width, square-off), 1,000 bounded candidates, same anchored
walk-forward (7 windows, 35 test days), sealed holdout 3-18 Dec
NOT opened. Real Yahoo ^NSEI 5m, 60 days, BS-model premiums.

- **0 / 1,000 passed** every gate. Only 26 were net-positive at all,
  and the top ones had 1-2 trades (luck, not evidence). Best with
  >= 8 trades: +Rs 303 over 8 trades, worst day -Rs 296. Best with
  >= 12 trades: +Rs 7 over 12 trades. Median candidate: -Rs 1,099.
  No candidate reached 30 trades (max 15) -- 35 test days at
  1 trade/day with filters cannot produce 30-trade evidence.
- Charges are the wall: median candidate paid Rs 441 charges on
  6 trades. Under Kotak pricing (brokerage Rs 0 first 30 days,
  then Rs 10/order; STT/GST/exchange still apply) the champion's
  walk-forward net improves from -Rs 101 to about +Rs 465 (month 1)
  / +Rs 182 (after), but that is still 12 trades -- not proof.
- **Rs 1,000 capital does not fit NIFTY options.** Lot 65: ATM
  premium ~Rs 78-138/share (1-3 days to expiry, IV 14%) costs
  Rs 5,054-8,947 per lot. A 50-point debit spread costs
  ~Rs 1,481-1,572 -- also above Rs 1,000. Only far-OTM options
  (300+ points away, ~Rs 321-675/lot near expiry) fit, and those
  are lottery tickets: delta ~0.19, theta eats ~45% of premium
  per day. Daily loss cap Rs 100-150 and Rs 100/day profit target
  (= 10% of capital per day) are not a viable options plan at
  Rs 1,000; no honest system can promise that.
- Equity swing proxy test (index ETF units, Rs 1,000, delivery
  charges ~0.15%): EMA swing rules lost Rs 10-33 over 60 days;
  buy-and-hold index units made +Rs 49. Small capital belongs in
  delivery/index units + paper trading until capital and evidence
  grow. Re-run training when the data store has ~120+ trading days
  (and real option premiums via a broker token), not before --
  re-running the same 60 days only manufactures overfitting.

## New signal families run (20 Dec 2026)

Bounded run, same data/windows/gates, sealed holdout NOT opened.
4 families never tried before: vwap_reversion (VWAP proxy, volume=0),
or_fade (failed opening-range breakout), expiry_week (1-2 days before
Tuesday expiry, never expiry day), iv_proxy (realized day-range regime).
157 candidates evaluated (spread stop filter removed the rest of the
240 grid), charges included.

- **0 / 157 passed.** Only 9 net-positive.
- expiry_week best: +Rs 915 but only 4 trades, 75% win -- luck-sized
  sample, not evidence. Median expiry_week candidate -Rs 616.
- or_fade best +Rs 481 on 3 trades. vwap_reversion and iv_proxy:
  every candidate net-negative (medians -Rs 2,479 / -Rs 1,853);
  best with >=10 trades was iv_proxy -Rs 597 / 16 trades.
- No candidate reached 30 trades. Total trials now 1,277.

Verdict unchanged: no proven edge. expiry_week is the only family
worth watching on paper as data grows; do not trade it live.
Re-run at 120+ trading days with real option premiums.
