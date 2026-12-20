# Expiry-Week Paper Strategy (challenger, paper only)

Himanshu's ask: NIFTY options intraday, small profit, loss bandha
hua. This is that strategy built properly -- as a **paper
challenger**, because the evidence does not justify live money.
**No profit is guaranteed.** Most candidates tested lost money
after charges; this one does too, once measured honestly (below).

## Rules

| Rule | Value |
|---|---|
| When | 1-2 days before Tuesday expiry only; **expiry day never** |
| Signal | First-hour move >= 0.05%, price on trend side of VWAP |
| Entry | 10:15-11:30, at most **1 trade/day** |
| Structure | Long ATM option (CE uptrend / PE downtrend), lot 65 |
| Defined risk | Max loss = debit paid; Rs 200 gross stop |
| Daily loss cap | **Rs 300 hard stop** (stop + charges ~Rs 258) |
| Target / lock | Rs 450 gross target; day locks at **+Rs 250 net** |
| Square off | 15:10, intraday only |
| Capital | Rs 10,000 **paper scale** (see reality check) |

Entry starts 10:15 because the first-hour signal reads prices up
to the 10:15 close; deciding earlier would use future prices
(look-ahead). The signal code enforces this even if a config asks
for an earlier start.

Config: `configs/nifty_expiry_week_paper.yaml`
Code: `algobot/expiry_week_paper.py`, hooked into the daily audit
cycle in `run_90day_logger.py`; each trading day appends one row to
`audit_logs/expiry_week_paper_record.csv` (idempotent per date).

## Backtest, sach-sach

Source: 20 Dec 2026 training run, candidate #142 in
`audit_logs/training_experiments_2026-12-20.csv`. Real Yahoo ^NSEI
5m bars, Black-Scholes-modelled option prices at 14% IV (no free
premium history exists), charges included, anchored walk-forward
(7 windows, 35 test days), sealed holdout NOT opened.

**Look-ahead correction (20 Dec 2026 evening):** candidate #142 was
first measured at entry 09:45 reading the 10:15 close, giving
+Rs 915 / 4 trades / 75% win. That number was future-price
contaminated and is withdrawn. Same candidate, same bars, same
windows, entry corrected to 10:15:

| Net after charges | Trades | Win | Worst day | Best day | Charges |
|---|---|---|---|---|---|
| **-Rs 1,024** | **4** | **0%** | -Rs 258 | Rs 0 | Rs 224 |

The whole +Rs 915 was the look-ahead: entries at 09:50 hit target
the same bar because the move had already happened by 10:15;
entering honestly at 10:20, all four days hit the stop. Pinned in
`tests/test_lookahead_guard.py`.

Four trades is luck-sized either way, and the median expiry_week
candidate lost Rs 616; across 1,277 total candidates **0 passed**
the gates (>= 30 trades, positive expectancy after charges, worst
day inside Rs 300). This runs on paper only to collect forward
trades until the sample means something, or to kill the idea
honestly if it bleeds -- current evidence says it bleeds.

## Rs 1,000 reality check

Real capital is Rs 1,000. An ATM NIFTY lot costs Rs 5,054-8,947
and a 50-point debit spread Rs 1,481+ (TRAINING_LOOP.md), so this
strategy **cannot be traded live with Rs 1,000** -- only far-OTM
lottery options fit, and those are not this strategy. Live options
need capital >= Rs 10,000, 30+ paper trades with positive
expectancy after charges, real option premiums (Upstox/Kotak), and
Himanshu's explicit yes. Until then: paper + data recording.

## High-frequency paper mode (100 trades/day)

Owner update 20 Dec 2026: 1 trade/day ki jagah up to **100 paper
trades/day**, daily loss cap phir bhi **Rs 300 hard stop**, real
paisa bilkul nahi. Config `configs/nifty_expiry_week_hf_paper.yaml`,
record `audit_logs/expiry_week_hf_paper_record.csv` (trades, gross,
**charges alag**, net, cap_hit, stopped_reason roz). Entry yahan
bhi 10:15 se hai (first hour pura hue bina signal nahi).

### Charges ka sach

| | |
|---|---|
| Charges per naked trade | ~Rs 59 (candidate #142: Rs 235 / 4) |
| 100 trades ke charges | **~Rs 5,900 / din** |
| Daily loss cap | Rs 300 |
| Sirf charges nikalne ko gross chahiye | Rs 5,900, matlab har trade avg +Rs 59 gross |

Matlab 100 trades aur Rs 300 cap ek saath tabhi chal sakte hain jab
lagbhag har trade jeete. Asal me din pehle rukega: har trade se
pehle bacha hua loss budget check hota hai, stop sikudta hai, budget
khatm to din band (`loss_budget_exhausted` / `daily_loss_cap`), ya
+Rs 250 profit lock. HF stop Rs 65 gross / target Rs 130 gross hai,
charges ke baad jeet ~+Rs 71, haar ~-Rs 124 -- breakeven ke liye
~64% win rate chahiye, har din, bina ruke. Ye mode paper par yehi
naapne ke liye hai ki charges kitna kha jate hain; ummeed yehi hai
ki record charges se doobta dikhega. 1-minute bars istemal hote
hain kyunki 5-minute par din me 75 bar hi hote hain.
