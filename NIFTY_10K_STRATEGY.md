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

## Backtest result (REAL data)

Data: **Yahoo Finance ^NSEI, 5-minute bars, 22 Sep – 18 Dec 2026**
(4,498 bars, 60 trading days), fetched via `algobot.live_data` (free,
15–20 min delayed). Index prices real hain; option prices Black-Scholes
model estimates hain (IV 14% assumed) kyunki Yahoo par NSE options history
nahi milti. Charges: brokerage Rs 20/order x 4 legs + GST + STT 0.1% sell
+ exchange/SEBI/stamp, plus 1 point bid-ask haircut har side.

| Metric | Value |
|---|---|
| Trades | 16 |
| Win rate | 6.2% (1/16) |
| Avg win / avg loss | Rs 244 / Rs -292 |
| Net P&L (charges ke baad) | **Rs -4,134** |
| Total charges | Rs 1,964 |
| Max drawdown | Rs -3,837 |
| Worst day / best day | Rs -299 / Rs 244 |
| Daily Rs 300 cap breach | 0 baar |

Matlab saaf hai: **risk discipline kaam karti hai** (worst day Rs 300 ke
andar), lekin **ye signal real data par paisa khota hai** — chhota stop
noise me hit hota hai aur charges har trade ka lagbhag aadha target kha
jate hain. Fake qa data par bhi result negative tha (25 trades, net
Rs -4,526). Isiliye ye paper-only hai; live paisa lagana is evidence par
galat hoga.

## Fake money (paper) kaise chalega — Groww par nahi

Groww me paper/fake-money mode nahi hai, aur uski API sirf real orders ke
liye hai — isliye **koi Groww login/API key nahi chahiye aur koi real
order nahi lagega**. Fake-money run TradeALGO ke andar hota hai:
`paper_run()` simulated trades ko PaperLog journal me daalta hai, daily
P&L dikhata hai, wahi Rs 300 daily cap ke saath. Groww connection sirf
future option hai, jab paper results real data par positive hon aur
Himanshu khud bole — tab bhi pehle chhota capital, hard kill switch ke saath.

## Chalana kaise hai

```
python scripts/backtest_nifty_spread.py            # real Yahoo ^NSEI 5m, 60d, fake money
python scripts/backtest_nifty_spread.py your.csv   # apna real 5-min data
```

Settings: `configs/nifty_10k_defined_risk.yaml`
Code: `algobot/nifty_spread.py`, tests: `tests/test_nifty_spread.py`
