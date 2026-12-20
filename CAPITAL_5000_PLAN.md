# Rs 5,000 Capital Plan (paper first, sach ke saath)

Owner update 20 Dec 2026: "5k tak toh kuch kr skta hu mai."
Ye plan Rs 5,000 ko NIFTY options me lagane ka plan **nahi** hai.
Ye Rs 5,000 scale par paper evidence jama karne ka plan hai, kyunki
maths abhi live ke khilaf hai. **Koi profit guarantee nahi hai.**
1,277 candidates me 0 pass hue hain; expiry-week ka +Rs 915 sirf
4 trades par tha (EXPIRY_WEEK_PAPER.md, TRAINING_LOOP.md).

## 1. ATM lot / spread maths (model estimate, real premium nahi)

Spot 25,808 (18 Dec 2026 last session), lot 65, Black-Scholes
estimate. Real premium broker option chain se hi milega; IV badla
toh premium badla. Entry expiry-week rules se Monday ko hota hai
(expiry Tuesday, 1 din pehle, ~1.23 din bache).

| Structure | IV 11% | IV 14% | IV 18% | Rs 5,000 me? |
|---|---|---|---|---|
| ATM naked, Monday (1.23d) | Rs 4,734 | Rs 5,896 | Rs 7,447 | Sirf IV bahut kam ho tab, buffer ~nil |
| ATM naked, 2.23d pehle | Rs 6,368 | Rs 7,932 | Rs 10,021 | Nahi |
| 50-pt debit spread, Monday | Rs 1,533 | Rs 1,550 | Rs 1,564 | Haan, debit fit hai |
| 100-pt debit spread, Monday | Rs 2,685 | Rs 2,798 | Rs 2,891 | Haan |

- Naked ATM Rs 5,000 me aam taur par **aata hi nahi**. Premium
  <= ~Rs 69/share ho tab debit <= Rs 4,485 + charges, buffer bachta
  hai. Isliye 5k paper config me `max_debit_points: 69` hai: mehenga
  din = no trade, zabardasti entry nahi.
- 50-pt spread ka debit fit hai, max loss = debit + charges
  (~Rs 1,550 + ~Rs 119 = ~Rs 1,669 normal broker) aur max profit
  ~Rs 1,700 gross. Lekin neeche wala risk maths spread ko bhi
  1-2% risk me fit nahi karta.

## 2. Risk: 1-2% = Rs 50-100, aur charges ki deewaar

| Daily cap | Capital ka % | Naked gross stop bacha (normal charges ~Rs 62) | Spread gross stop bacha (charges ~Rs 119) |
|---|---|---|---|
| Rs 50 (1%) | 1% | Charges hi cap se zyada | Charges hi cap se zyada |
| Rs 100 (2%) | 2% | ~Rs 38 = 0.6 premium point | Negative |
| Rs 150 | 3% | ~Rs 88 = 1.4 point | ~Rs 31 |
| Rs 300 (10k scale wala) | 6% | ~Rs 238 | ~Rs 181 |

Sach: Rs 50 risk par trade charges me hi doobta hai. Rs 100 risk
par gross stop 0.6 premium point hai -- normal 5-minute noise itna
hota hi hai, stop baar-baar hit hoga. Isi liye ye scale paper par
naapa jayega, live nahi. Rs 300/day cap Rs 5,000 par 6% hai; 17
full-cap din capital khatm kar sakte hain. Wo risk owner ko jaan
boojh kar lena hoga, chupke se nahi.

5k paper discipline (config `configs/nifty_expiry_week_5k_paper.yaml`):

| Rule | Value |
|---|---|
| Capital (paper scale) | Rs 5,000 |
| Trade | Expiry-week signal, Monday only in practice, expiry day never, 1 trade/day |
| Structure | Long ATM, sirf premium <= Rs 69/share (debit + charges + buffer <= Rs 5,000) |
| Gross stop / target | Rs 40 / Rs 160 |
| Daily loss cap | **Rs 100 hard (2%)** |
| Profit lock | +Rs 100 net, din band (2%; Rs 200-300/day = 4-6%/day, ummeed nahi) |
| Weekly loss cap | Rs 300 (6%), phir hafta band |
| Monthly review stop | -Rs 500 (10%) par ruk kar review, size badhana mana |

Breakeven win rate is setup par: net jeet ~+Rs 98, net haar
~-Rs 102 (normal charges) matlab ~51% jeet chahiye sirf barabar
rahne ko, stop noise-tight hone ke bawjud. Kotak Rs 10/order par
net jeet ~+Rs 121 / haar ~-Rs 79, breakeven ~40% -- charges kam
hone se maths sudharta hai, edge paida nahi hota.

100 trades/day is capital par namumkin hai: charges hi
~Rs 62 x 100 = ~Rs 6,200/day, poore capital se zyada. HF mode
Rs 10,000 paper scale par hi rahega, 5k par nahi.

## 3. Charges: Kotak vs normal (20 Dec 2026 ko verify, badal sakte hain)

Round-trip charges, 1 lot, premium ~Rs 91-100, statutory rates
current (options STT sell side 0.15% of premium from 1 Apr 2026,
NSE transaction 0.03553%, SEBI 0.0001%, stamp buy 0.003%,
GST 18% on brokerage + exchange + SEBI). Note: purane configs me
STT 0.1% likha hai, wo purana rate hai; 5k config me 0.15% hai.

| Brokerage | Naked round trip | 50-pt spread round trip (4 orders) |
|---|---|---|
| Normal Rs 20/order | ~Rs 61-63 | ~Rs 119 |
| Kotak Neo Rs 10/order (F&O, first 30 days ke baad) | ~Rs 38-39 | ~Rs 72 |
| Kotak Neo Rs 0 (naya account, pehle 30 din) | ~Rs 14-15 | ~Rs 24 |

Kotak pehle 30 din brokerage Rs 0 deta hai, phir F&O Rs 10/order.
STT/GST/exchange/stamp koi broker maaf nahi kar sakta. Account
kholne se pehle Kotak ki apni charges page par dobara verify karna;
plan kisi ek broker ke offer par tika nahi hai. Paper record
normal Rs 20/order charges par chalega (conservative), Kotak
scenario sirf comparison ke liye hai.

## 4. Paper me joda gaya

- `configs/nifty_expiry_week_5k_paper.yaml` -- upar wali discipline.
- `algobot/capital_5k.py` -- maths, affordability/risk gates,
  `record_5k_day()` jo roz ek row
  `audit_logs/expiry_week_5k_paper_record.csv` me likhta hai
  (idempotent per date, charges ke baad net, paper only label).
- Daily audit cycle (`run_90day_logger.py`) me fail-soft hook:
  10k expiry-week aur HF record ke saath 5k record bhi banta hai.
  audit_logs kabhi delete nahi hoga.

Umeed sach wali rakho: zyadaatar Monday premium Rs 69 se upar
hoga, matlab no-trade row. Wahi is plan ka pehla saboot hai ki
Rs 5,000 naked ATM ke liye chhota hai. Spread variant tabhi
paper me aayega jab owner 4-6% daily risk jaan boojh kar approve
kare, ya capital Rs 10,000 ho.

## 5. Live kab jaana hai: gates (sab pure, tabhi)

1. **Evidence:** 30+ forward paper trades (5k ya 10k scale) charges
   ke baad positive expectancy, worst day cap ke andar, sealed
   holdout ek baar khula aur pass. Abhi: 4 backtest trades, 0/1,277
   pass -- gate band hai.
2. **Real premium:** Upstox analytics token ya Kotak API se asal
   option chain premium record ho raha ho; BS model par live nahi.
3. **Capital fit:** debit + charges + buffer capital ke andar bina
   buffer khaye. Rs 5,000 par naked ATM aam din fit nahi; ya toh
   capital >= Rs 10,000, ya spread ke liye owner-approved bada
   daily risk (likhit me, % samajh kar).
4. **Broker ready:** Kotak (ya jo bhi) account, F&O segment active,
   charges page verify, square-off/expire hone par STT samjha hua.
   API order route ho toh SEBI static-IP/algo rules pehle check.
5. **Owner ka explicit yes** us specific live plan par. Paper pass
   hona apne aap live permission nahi hai.
6. **Pehla live size sabse chhota:** 1 lot, 1 trade/day, daily cap
   wahi jo paper me tha, pehle 20 live trades ke baad review.
   Loss cap hit = din band, revenge trade kabhi nahi.

Gate pure na hon toh jawab "no trade" hai. Rs 5,000 bachana bhi
is plan ka ek valid result hai: delivery/index units + paper
seekhna, jab tak capital aur saboot dono badhein.

Educational plan hai, personalized financial advice nahi.
Trading me loss ho sakta hai; F&O me zyadaatar retail traders
paisa khote hain.
