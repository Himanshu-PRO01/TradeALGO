# NIFTY Rs 10,000 Defined-Risk Spread — Paper / Backtest Only

Simple words me: ye script bada jackpot nahi dhoondhti. Ek din me **ek hi
trade**, chhota profit target, aur loss pehle se bandha hua. Target hit ya
loss limit — dono me din khatam, overtrading nahi.

**Live paisa mat lagao.** Live execution is repo me locked hai. Pehle paper
trading me isko real market data par chalao, phir hi aage socho. Profit ki
koi guarantee nahi hai — neeche backtest khud negative hai, wahi sach hai.

## Rules

- Capital Rs 10,000, NIFTY 1 lot (65 units), intraday only.
- Structure: debit spread — ATM option buy, 50 points door wala sell.
  Max loss = diya gaya debit (defined risk), theta ka asar naked buy se kam.
- Entry: trend pullback — EMA20 > EMA50 aur price VWAP ke upar ho toh dip
  ke baad EMA20 ke upar wapas close par CE spread; ulta PE spread.
  Sideways din (opening range bahut chhota/bada) = no trade.
- Time: entry 09:45–13:30, square-off 15:10. **Tuesday (expiry day) no
  trade** — theta sabse tez wahi khata hai.
- Per-trade stop Rs 170 gross, target Rs 380 gross (~Rs 255 net charges ke
  baad). Din ka profit Rs 200 cross = band. Din ka max loss **Rs 300 hard
  stop**, hafte ka max loss Rs 600. Din me max **1 trade**.

## Risk ka sach (minimum possible kitna hai)

Per-trade net risk Rs 100–150 is structure me honestly possible nahi hai:

1. Spread ke 4 order legs ke charges hi lagbhag **Rs 125** hain
   (brokerage Rs 20 x 4 + GST + STT + exchange fees).
2. Rs 120 ka gross stop sirf ~1.9 premium points hai — normal 5-minute
   noise use har baar hit karta hai. Backtest me Rs 120 stop par win rate
   **0%** aaya.
3. Isliye minimum practical setting: stop Rs 170 gross + charges =
   worst day lagbhag **Rs 295**, jo Rs 300 daily limit ke andar hai.

## Backtest result (fake data — sirf rules check karne ke liye)

Data: `qa/realistic_nifty_5min.csv` — realistic lekin **fake** data,
90 din (May–Sep 2026), option prices Black-Scholes model (IV 14% assumed),
charges aur bid-ask haircut included.

| Metric | Value |
|---|---|
| Trades | 25 |
| Win rate | 20% |
| Avg win / avg loss | Rs 254 / Rs -290 |
| Net P&L (charges ke baad) | **Rs -4,526** |
| Total charges | Rs 3,026 |
| Max drawdown | Rs -4,228 |
| Worst day / best day | Rs -299 / Rs 267 |
| Daily Rs 300 cap breach | 0 baar |
| Profit-lock days | 5 |

Matlab saaf hai: **risk discipline kaam karti hai** (worst day Rs 300 ke
andar raha), lekin **is signal ka edge is data par nahi hai** — charges
kha jate hain. IV 12% par net Rs -5,142, IV 16% par Rs -3,585; har haal
negative. Isiliye ye paper-only hai. Real data par paper trading me
positive expectancy dikhe bina live paisa lagana galat hoga.

## Chalana kaise hai

```
python scripts/backtest_nifty_spread.py            # bundled fake data
python scripts/backtest_nifty_spread.py your.csv   # apna real 5-min data
```

Settings: `configs/nifty_10k_defined_risk.yaml`
Code: `algobot/nifty_spread.py`, tests: `tests/test_nifty_spread.py`
