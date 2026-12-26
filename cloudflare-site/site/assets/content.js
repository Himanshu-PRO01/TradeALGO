/* ============================================================
   TradeALGO — full content for every page (like the old website)
   To change a page's extra text, edit only this file.
   Numbers come from data.js — never write a fake number.
   ============================================================ */
(function () {
  const D = window.TA_DATA, P = D.paper;
  const sec = (title, sub, inner) =>
    `<div class="section"><div class="section-head"><h3>${title}</h3>${sub ? `<p>${sub}</p>` : ""}</div>${inner}</div>`;
  const checks = items =>
    `<ul class="checklist">${items.map(i => {
      const s = Array.isArray(i) ? String(i[0] ?? "") : String(i ?? "");
      const marker = s[0];
      const text = marker === "✓" || marker === "!" || marker === "x" ? s.slice(1) : s;
      return `<li class="${marker === "!" ? "warn" : marker === "x" ? "no" : ""}"><span>${text}</span></li>`;
    }).join("")}</ul>`;
  const cards = list =>
    `<div class="grid three">${list.map(c =>
      `<div class="card"><h4>${c[0]}</h4><div class="sub" style="font-size:14.5px">${c[1]}</div></div>`).join("")}</div>`;
  const steps = list =>
    `<div class="steps">${list.map((s, i) =>
      `<div class="step-card"><div class="step-num">${i + 1}</div><h4>${s[0]}</h4><p>${s[1]}</p></div>`).join("")}</div>`;
  const faq = list => list.map(f =>
    `<details class="faq"><summary>${f[0]}</summary><p>${f[1]}</p></details>`).join("");
  const table = (head, rows) =>
    `<div class="card" style="margin-top:14px"><div class="tablewrap"><table>
      <tr>${head.map(h => `<th>${h}</th>`).join("")}</tr>
      ${rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join("")}</tr>`).join("")}
    </table></div></div>`;
  const quick = list =>
    `<div class="quick">${list.map(q =>
      `<a href="#${q[0]}"><div class="q-ic">${q[1]}</div><h4>${q[2]}</h4><p>${q[3]}</p></a>`).join("")}</div>`;

  const riskTable = table(["Rule", "Limit", "Why"], [
    ["Risk per trade", "0.5–1% of capital (never above 2%)", "So one bad trade does not end the account"],
    ["Daily max loss", `₹${D.rules.dailyMaxLoss} hard stop`, "Keep a bad day small; there is another chance tomorrow"],
    ["Daily profit lock", `+₹${D.rules.dailyProfitLock}, then stop`, "Do not give won money back to the market"],
    ["Expiry day (Tuesday)", "Never trade", "0DTE theta eats the buyer — tested, every variant lost"],
    ["Real money", "Only after paper proof + owner approval", "Putting money in without proof is gambling"],
  ]);

  const EXTRA = {
    desk:
      sec("Today's plan — 3-step checklist", "The same order every day, never in reverse",
        steps([
          ["Check the market", "Look at the price and chart above. Yahoo data is delayed, so a LIVE label never appears — Delayed when the market is open, last-session data when it is closed, with a timestamp."],
          ["Test an idea", "Pick an idea in the Strategy Builder and run a test on real data. Charges are counted, so the result is close to the truth."],
          ["Keep it on paper", "An idea that survives the test goes to paper trading. Real money only when the paper record shows positive expectancy."],
        ])) +
      sec("Risk rules", "These rules apply on every page", riskTable) +
      sec("Start quickly", "",
        quick([
          ["guide", "📖", "How to use this site", "Page-by-page guide — which page for which task."],
          ["builder", "🧠", "Strategy Builder", "Run your first test in 3 easy steps — no coding needed."],
          ["paper", "📝", "Paper Trading", `${P.daysRecorded}/${P.daysTotal} days of real record — ${P.net < 0 ? "still negative, not hidden" : "the truth after charges"}.`],
          ["markets", "📈", "Live Markets", "NIFTY price and chart, with an honest Delayed / last-session label."],
          ["reality", "🛡️", "Reality Check", "How much charges eat — look at this before increasing trade frequency."],
        ])) +
      sec("Data honesty", "The biggest rule of this site",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓<b>Real data only:</b> price and chart come from Yahoo Finance delayed/last-session data, with a timestamp."],
          ["✓<b>Never a fake number:</b> if data does not load, the page says so clearly — a made-up price or chart is never shown."],
          ["✓<b>The label does not lie:</b> delayed Yahoo data is not called LIVE; when the market is closed, it says “Market closed · last session”."],
          ["!<b>The paper record is negative</b> (" + "−₹" + Math.abs(P.net).toLocaleString("en-IN") + ") — so no real money at all for now."],
        ])}</div>`),

    how:
      sec("The full system, step by step", "Record → Test → Paper → Decide",
        steps([
          ["Record", "Every trading day, NIFTY 5-minute candles are recorded. A broker token is needed for option premiums — without it, no premium is invented."],
          ["Test", "Every idea is tested bar by bar: the trade is taken on the <b>next</b> bar after the signal candle — no look-ahead bias."],
          ["Charges", "Brokerage, STT, exchange charges, GST and slippage — what remains after all of them are deducted is the real result."],
          ["Paper trade", "An idea that passes the test runs in the 90-day paper record, with a ₹" + D.rules.dailyMaxLoss + " daily hard stop."],
          ["Decide", "Real money only when paper expectancy is positive after charges and the owner approves."],
        ])) +
      sec("The truth so far", "Numbers from the audit ledger, not a guess",
        cards([
          ["Candidates tested", `<b>${D.candidatesTested.toLocaleString("en-IN")} strategy candidates</b> were tested — trend, pullback, breakout, VWAP, expiry-week, all families.`],
          ["Passed all gates", "<b>0.</b> Positive expectancy + enough trades + drawdown limit — no candidate passed all three gates together. This is normal."],
          ["Paper record", `<b>${P.daysRecorded}/${P.daysTotal} days, ${P.trades} trades, ${P.winPct}% won,</b> net ${P.net < 0 ? "−" : "+"}₹${Math.abs(P.net).toLocaleString("en-IN")} after charges. Last recorded ${P.lastRecorded}.`],
        ])) +
      sec("Frequently asked questions", "",
        faq([
          ["Does this site place real orders?", "No. Live orders are hard-locked. This site is only for testing and paper trading — fake money, real data."],
          ["Is profit guaranteed?", "Absolutely not. No strategy wins in every market. This site's job is to show real numbers instead of false hope."],
          ["Where does the data come from?", "Yahoo Finance delayed/last-session candles, with a timestamp. When a broker token (Upstox/Kotak) is connected, a live feed and the option chain will be recorded."],
          ["When will real money be used?", "When the paper record shows positive expectancy after charges, the sealed holdout passes, and the owner personally approves. Not before that."],
        ])),

    build:
      sec("The 5 parts of building a strategy", "Every good strategy has these five things",
        steps([
          ["Entry rule", "When to buy — one clear condition. Example: the short trend moves above the long trend."],
          ["Exit rule", "When to sell — target, trend reversal, or end of day (square-off). Without an exit, a strategy is incomplete."],
          ["Stop-loss", "How much loss to take and exit if the idea proves wrong. This is decided in advance and does not change midway."],
          ["Position size", "How much to buy — based on risking 0.5–1% of capital. The Position Size page does this calculation."],
          ["Test", "On real data, with charges, out-of-sample. What loses in the test does not go to paper either."],
        ])) +
      sec("4 ready-made ideas", "These four are available in the Builder",
        cards([
          ["Going up — go with it", "Trend following. While the short average is above the long average, go with it; when it falls below, exit."],
          ["Buy the dip", "Buy during a sharp fall in an uptrend, sell on the recovery. Oversold RSI is its signal."],
          ["Breakout", "Enter when price breaks the recent high and moves up. False breakouts are its biggest weakness."],
          ["Calm market fade", "Expect a bounce when the market falls too much. Catching a falling knife is risky — a stop-loss is essential."],
        ])) +
      sec("Mistakes everyone makes", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["x<b>Look-ahead bias:</b> making a signal after seeing a future candle. The backtest looks beautiful, in reality it is zero."],
          ["x<b>Forgetting charges:</b> profit appears before charges and disappears after them. Always look at the number after charges."],
          ["x<b>Overfitting:</b> tuning so much on old data that the strategy only memorizes it. It fails on new data."],
          ["x<b>Small sample:</b> the result of 10–20 trades can be luck, not proof. 100+ trades are needed."],
          ["✓<b>The right way:</b> one idea, clear rules, real data, charges, an out-of-sample test, then paper."],
        ])}</div>`),

    guide:
      sec("First visit — 3 steps", "Start here",
        quick([
          ["desk", "🏠", "1 · See the market", "Trading Desk — NIFTY price, market status, 5-min chart. Context, not a signal."],
          ["builder", "🧠", "2 · Test + validate", "Strategy Builder — pick idea + risk + capital → RUN THE TEST → 🔬 Validate."],
          ["paper", "📝", "3 · Paper trade it", "Paper Trading — the 90-day record + pre-trade rule check before any trade."],
        ])) +
      sec("Workflow A — I want to plan a trade", "5 steps, in this order",
        steps([
          ["Market Research", "Open Market Research. Is NIFTY trending up, down, or unclear? Skip the trade on 'unclear'."],
          ["Spread calculator", "Open Option Breakeven. Fill instrument, direction, capital, strikes, premiums (premiums from your broker — the site has no live premiums). Press CHECK SPREAD."],
          ["Rationale check", "Below the calculator: type WHY you want this trade. Press CHECK RATIONALE + RULES. If it says CONTRADICTS DATA or UNCLEAR RATIONALE → rewrite or skip."],
          ["Pre-trade rule check", "Open Paper Trading or Journal. Fill proposed trade + max loss + today's P/L + trades done. Press CHECK MY RULES."],
          ["Log it (paper)", "If all 3 said pass → log the paper trade in Journal. Wait for outcome. Update P/L later."],
        ])) +
      sec("Workflow B — I want to test an idea", "From idea to validated strategy",
        steps([
          ["Pick idea + risk + money", "Open Strategy Builder. Choose idea (trend, pullback, breakout, fade, kalman), risk style (safe/normal/bold), test money."],
          ["RUN THE TEST", "See: trades, won/lost, charges, net after charges, worst fall. Look at the full trade list — every trade's buy/sell/why."],
          ["🔬 Validate", "Press Validate. 5 statistical checks: sample size (≥30 trades), OOS (70/30 split), cost sensitivity (2× charges still positive?), robustness (other risk styles also win?), concentration (biggest win ≤50% of net profit?). Plus AI coach verdict."],
          ["If pass → paper trade", "A pass means paper-trade-ready, not real-money-ready. Log in Journal. Track the paper result."],
          ["If fail → try again or move on", "Failure is the common outcome. Try a different idea, risk style, or accept that the idea doesn't work."],
        ])) +
      sec("Page-by-page — click any to open", "13 pages, one job each",
        quick([
          ["desk", "🏠", "Trading Desk", "Delayed price, market status, 5-min chart, 90-day paper record."],
          ["research", "🔎", "Market Research", "SMA 20/50, RSI 14, day range — facts only, no prediction."],
          ["builder", "🧠", "Strategy Builder", "Test an idea on real NIFTY data — charges and slippage counted."],
          ["backtest", "📊", "Backtest", "Compare ready-made ideas. Config strategies. AI photo (off)."],
          ["breakeven", "⏳", "Option Breakeven", "Spread calculator + rationale check + synthetic options backtest."],
          ["paper", "📝", "Paper Trading", "90-day record + pre-trade rule check before any trade."],
          ["journal", "📒", "Journal", "Log paper trades — saved in your browser only."],
          ["aiagent", "🤖", "AI Strategy Agent", "Nvidia AI chat — coach, not oracle. Never predicts profit."],
          ["position", "🧮", "Position Size", "Position size = (Capital × Risk%) ÷ stop distance."],
          ["practice", "🎯", "Practice Room", "Buy/sell paper NIFTY units. ₹10,000 fake balance."],
          ["reality", "🛡️", "Reality Check", "What 10 or 100 trades/day costs in charges."],
          ["markets", "📈", "Markets (Delayed)", "Same as Desk — price + chart + auto-refresh."],
          ["testlab", "🧪", "Test Lab", "Validation system — walk-forward, sealed holdout."],
        ])) +
      sec("What the numbers mean", "Short glossary",
        table(["Term", "Meaning"], [
          ["After charges", "Net result after brokerage, STT (0.15%), exchange, GST, slippage. The only number that counts."],
          ["Sample size", "How many trades the test produced. Fewer than 30 = not proof, anecdote only."],
          ["OOS (out-of-sample)", "Tune on 70% of data, test on 30% never seen. Negative OOS = overfit."],
          ["Worst fall / drawdown", "Biggest peak-to-trough decline during the test."],
          ["Win rate", "Fraction of trades closed positive. 40% can still profit at 2:1 reward."],
          ["Cost % of profit", "Charges / max profit. Above 15% is rejected by the guard."],
        ])) +
      sec("What this site is NOT", "The honesty contract",
        `<div class="card" style="margin-top:14px">${checks([
          ["xNot a signal service."],
          ["xNot a guarantee of profit. No strategy wins in every market."],
          ["xNot live market data. Yahoo data is delayed — labels stay 'Delayed' everywhere."],
          ["xNot SEBI-registered advice. Educational tool only."],
          ["xNot an AI that finds winning strategies. " + D.candidatesTested.toLocaleString("en-IN") + " candidates tested — 0 passed all gates."],
          ["xNot real money. Live orders are hard-locked OFF."],
        ])}</div>`) +
      sec("Warning signs — stop and validate", "Catch bad trades before real money does",
        `<div class="card" style="margin-top:14px">${checks([
          ["!<b>'I'm sure about this trade'</b> — you're not. Validate."],
          ["!<b>'5/5 checks passed, so it must work'</b> — 5/5 means paper-trade-ready, not real-money-ready. Log it in Journal."],
          ["!<b>'I'll skip validation this once'</b> — that's the trade you'll regret."],
          ["!<b>'The AI said promising'</b> — the AI is a coach, not an oracle. It can't predict."],
        ])}</div>`) +
      sec("Common questions", "",
        faq([
          ["Can I place real orders?", "No. Live orders are hard-locked OFF by design. Paper only."],
          ["Is the data live?", "No — Yahoo data is delayed. Every page labels it 'Delayed', never 'LIVE'."],
          ["Will the AI find a winning strategy?", "No. " + D.candidatesTested.toLocaleString("en-IN") + " candidates tested — 0 passed all gates. The AI is a coach (reviews your reason, validates checks) not an oracle."],
          ["How much money do I need?", "Paper trading works at any capital. Real-money options need ₹5,000+ and a proven edge — no strategy on the site currently has one."],
          ["Is this SEBI-registered advice?", "No. Educational tool. For personal advice, consult a SEBI-registered adviser."],
        ])),

    pricing:
      sec("Who this is for", "One customer. One problem. One tool.",
        cards([
          ["Small-capital F&O traders", "You trade NIFTY options with ₹1,000–₹50,000 and charges decide whether you survive."],
          ["Burned by signal sellers?", "No signals here, no sure-shot calls. A tool that grades your idea and shows its work."],
          ["The problem", "You do not know if your strategy works after charges. Most do not — find out on paper."],
        ])) +
      sec("Free vs Pro", "Safety is never paywalled",
        table(["", "Free ₹0", "Pro ₹199/month (planned)"], [
          ["Builder + 5-check Validator", "✓ fair-use free", "✓ unlimited + history"],
          ["Guard, rule check, rationale check", "✓ free forever", "✓"],
          ["Saved strategies + compare", "—", "✓"],
          ["Weekly pattern digest", "—", "✓ your mistakes, not predictions"],
          ["Signals / profit guarantee", "Never", "Never"],
        ])) +
      sec("Common questions", "",
        faq([
          ["Can I pay for Pro today?", "No. Pro is not live and this site takes no payment. The waitlist only counts interest — saved in your browser until a real waitlist opens."],
          ["Will Pro make me profit?", "No tool can promise that, and this one does not. Pro saves time and history; the Validator still rejects most strategies, including yours."],
          ["Why charge at all?", "Saved strategies, history and the weekly digest cost effort to run. Safety checks stay free so protection never costs money."],
        ])),

    position:
      sec("Understand the formula", "A one-line calculation that protects the whole account",
        `<div class="card" style="margin-top:14px">
           <div class="big" style="font-size:21px">Quantity = (Capital × Risk %) ÷ |Entry − Stop-loss|</div>
           <p class="sub" style="font-size:14.5px">Example: capital ₹5,000, risk 1% = ₹50 max loss. Entry ₹25,800, stop ₹25,750 — distance 50 points.
           Quantity = 50 ÷ 50 = <b>1 unit</b>. If the stop is farther away, the quantity falls by itself — that is the power of this formula.</p>
         </div>`) +
      sec("Risk by capital", "Real numbers for the ₹5,000 plan",
        table(["Capital", "1% risk", "2% risk (max)", "The truth"], [
          ["₹1,000", "₹10", "₹20", "Charges alone are more than this — options are impossible"],
          ["₹5,000", "₹50", "₹100", "Naked option charges ~₹61 — larger than the risk budget"],
          ["₹10,000", "₹100", "₹200", "A debit spread is possible, but paper still comes first"],
        ])) +
      sec("Remember the rules", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Risk per trade <b>0.5–1%</b>, never above 2%."],
          ["✓The total risk of all open trades (portfolio heat) is <b>not more than 6%</b>."],
          ["xDo not <b>average down</b> in a losing trade — that only makes the mistake bigger."],
          ["xDo not <b>move the stop-loss farther away</b>. The stop stays where it was decided at the start."],
          ["!If the quantity comes to 0, <b>skip</b> the trade — that is also a correct decision."],
        ])}</div>`),

    journal:
      sec("What to write in the journal", "Not only profit/loss, the reason too",
        cards([
          ["Before the trade", "What the setup was, why the entry was taken, where the stop was, what the target was. Write this first; memory deceives later."],
          ["After the trade", "The actual entry/exit, charges, net result. How different it was from the plan — that is the real lesson."],
          ["Type of mistake", "Early entry, moved stop, large size, a revenge trade, or just variance. Write the type and the pattern will show."],
        ])) +
      sec("Weekly review checklist", "15 minutes every week",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Win rate, average win, average loss — calculate <b>expectancy</b>: (Win% × Avg Win) − (Loss% × Avg Loss)."],
          ["✓Which setup is giving money and which is eating it — <b>stop the losing one</b>."],
          ["✓Count the trades that broke rules. Improve the process; do not chase the outcome."],
          ["!Do not <b>change the strategy</b> after one trade. At least ~30 trades of new evidence are needed."],
        ])}</div>`) +
      sec("Process vs outcome", "Good process, bad result = normal variance",
        table(["", "Good result", "Bad result"], [
          ["<b>Good process</b>", "Repeat it", "Normal variance — do not change the rules"],
          ["<b>Bad process</b>", "Luck — still fix the habit", "Fix the mistake"],
        ])),

    practice:
      sec("The right way to practice", "Fake money, real discipline",
        steps([
          ["Make a plan", "Before pressing Buy, write: why am I buying, where is the stop, what is the target."],
          ["Start with one unit", "Keep the size small. The aim of practice is to learn, not to build a score."],
          ["Count the charges", "Approx ₹" + D.chargePerTrade + " in charges is deducted on every round trip — the same happens in real trading."],
          ["Write in the journal", "Record every practice trade on the Journal page, with the lesson."],
        ])) +
      sec("Pay attention", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["!The price is the <b>real last price</b> — when the market is closed, the price does not move. This is not a bug, it is the truth."],
          ["✓The balance is fake (starts at ₹10,000) — so mistakes are cheap. That is the benefit of practice."],
          ["xWinning in practice is <b>not proof</b>. Proof comes from Strategy Builder tests + the paper record."],
        ])}</div>`),

    breakeven:
      sec("The real maths of an option buyer", "Premium, theta and lot size",
        cards([
          ["Breakeven", "A call buyer needs price above strike + premium at expiry, a put buyer needs it below strike − premium. Charges are extra."],
          ["Theta (time decay)", "Every day the premium wears away, fastest on expiry day. That is why expiry-day buying has been tested — every variant lost."],
          ["Lot size 65", "One NIFTY lot has 65 units (Dec 2026 contracts). If the premium is ₹90, one lot = ₹5,850."],
        ])) +
      sec("The truth at ₹5,000 capital", "The real cost of an ATM lot",
        table(["IV (volatility)", "ATM premium / lot", "Fits in ₹5,000?"], [
          ["11% (calm market)", "≈ ₹4,734", "Barely, with no buffer"],
          ["14% (normal day)", "≈ ₹5,896", "No — larger than the capital"],
          ["18% (fast market)", "≈ ₹7,447", "Absolutely not"],
        ])) +
      `<div class="note">A 50-point debit spread has a debit of approx ₹1,550 and a max loss with charges of ~₹1,669 —
       at ₹5,000, even this is one-third of the capital. That is why options are <b>paper-only</b> for now.
       Proof first, then money.</div>` +
      sec("Protection from ruin", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓A buyer's max loss = premium + charges. It cannot go beyond this — this is defined risk."],
          ["xFar-OTM cheap options are a lottery: delta ~0.19, theta ~45%/day. Cheap does not mean good."],
          ["!Daily loss cap ₹" + D.rules.dailyMaxLoss + " — when the cap is hit, the day ends, whether you feel like continuing or not."],
        ])}</div>`),

    backtest:
      sec("Is a backtest right or false — 6 checks", "Test every result against these",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓<b>No look-ahead:</b> the signal formed on one candle, the trade is on the next bar. Looking at the future is not allowed."],
          ["✓<b>Charges included:</b> brokerage + STT + exchange + GST + slippage, all deducted."],
          ["✓<b>Out-of-sample:</b> tune on old data, judge on new data the strategy has never seen."],
          ["✓<b>Trade count:</b> 100+ trades minimum. Fewer means a story, not evidence."],
          ["✓<b>Robustness:</b> the result should not collapse when a parameter changes a little. A sharp peak = overfit."],
          ["!<b>Multiple testing:</b> trying 200 variants and picking the best is picking luck. That is why a record of " + D.candidatesTested.toLocaleString("en-IN") + " candidates is kept here."],
        ])}</div>`) +
      sec("How to read the result", "",
        cards([
          ["Net after charges", "The first number. Profit before charges is only for show."],
          ["Win rate alone means nothing", "A 40% win rate at 2:1 reward is profitable. A 90% win rate sinks with small wins + one big loss."],
          ["Worst fall (drawdown)", "The worst fall. This decides both your sleep and your capital."],
          ["Expectancy", "(Win% × Avg Win) − (Loss% × Avg Loss). Move ahead only if it is positive, after charges."],
        ])) +
      sec("The meaning of the three tabs", "",
        table(["Tab", "What it is", "Status"], [
          ["Tested & ready-made", "4 core ideas, the same engine as in the Builder", "Works — real data"],
          ["AI photo-to-strategy", "Building a strategy from a photo", "Owner AI key needed — off on the public site, no fake result"],
          ["Load from configs", D.strategiesInRepo + " YAML strategies in the GitHub repo", "They run in the Python platform"],
        ])),

    reality:
      sec("Where charges are deducted", "The real bill for every trade",
        table(["Charge", "On what", "Note"], [
          ["Brokerage", "Per order", "Typical broker ~₹20/order, Kotak Neo ₹10, first 30 days ₹0 (after verifying)"],
          ["STT", "On sell-side premium", "0.15% on options — the broker cannot waive it"],
          ["Exchange + SEBI fees", "On turnover", "Small, but it applies on every trade"],
          ["GST", "18% on brokerage + fees", "The broker cannot waive GST either"],
          ["Stamp duty", "On the buy side", "Depends on the state"],
          ["Slippage / spread", "The bid-ask difference", "In options, this is often the biggest hidden cost"],
        ])) +
      sec("The truth about frequency", "",
        cards([
          ["1 trade/day", "Charges ~₹" + D.chargePerTrade + "/day. Manageable on ₹5,000 capital — if the edge is real."],
          ["10 trades/day", "Charges ~₹610/day. More than 12% is needed every day just to break even."],
          ["100 trades/day", "Charges ~₹6,100/day — more than the whole capital. This mode is paper-only, to measure charges."],
        ])) +
      `<div class="note">SEBI studies repeatedly show that most individual F&amp;O traders lose money.
       Charges and frequency are among the biggest reasons. Fewer trades, a clear setup, plenty of patience — that is the protection.</div>`,

    testlab:
      sec("The full validation system", "Protection from fooling yourself",
        steps([
          ["Walk-forward", "Split the data into pieces: tune on the older part, test on the next, then move forward. Do not trust a single test."],
          ["Hard gates", "Positive expectancy (after charges) + close to 100 trades + drawdown within the limit. One gate fails = the candidate fails."],
          ["Sealed holdout", "The last 20% of the data is kept closed. It will open once, only for a candidate that passes."],
          ["Champion / challenger", "A new idea must first beat the champion on paper; only then does it get a place."],
        ])) +
      sec("Experiments so far", "The record is open",
        table(["Run", "Candidates", "Result"], [
          ["First training run", "120", "0 passed — all net-negative"],
          ["Large run", "1,000", "0 passed — only 26 net-positive, and those were luck from 1–2 trades"],
          ["New signal families", "157", "0 passed — VWAP, opening-range, expiry-week, IV proxy"],
          ["<b>Total</b>", "<b>" + D.candidatesTested.toLocaleString("en-IN") + "</b>", "<b>0 passed.</b> That is why real money has not been used."],
        ])) +
      sec("Decay check", "What if the live result differs from the backtest?",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓If rolling 50-trade expectancy turns negative, <b>pause/review</b> the strategy."],
          ["✓If live drawdown reaches ~1.5× the backtest max drawdown, halve the size or stop."],
          ["!Do not change the rules after one loss — understand the difference between variance and decay."],
        ])}</div>`),

    research:
      sec("How to read indicators", "Many indicators together = just one signal",
        cards([
          ["Trend (20 vs 50 average)", "Short average above long = uptrend. Below = downtrend. Trading against the trend is costly."],
          ["RSI 14 (momentum)", "Above 70 is hot, below 30 is cold. RSI alone is not a signal — read it with the trend."],
          ["Session range", "The day's high-low. A large range = a fast day, a small range = a calm day. Stop and target are decided from this."],
          ["Volume / VWAP", "Volume in index data often comes as 0 — so VWAP is not reliable here, and the site does not show it either."],
        ])) +
      sec("Recognize the regime", "Every strategy does not work in every season",
        table(["Market", "How to recognize it", "Which approach fits"], [
          ["Trending", "Higher high, higher low; averages are apart", "Trend following / breakout"],
          ["Range-bound", "Price is moving inside a band", "Buy the dip / fade"],
          ["High volatility", "Large candles, large range", "Small size, defined risk, or no trade"],
          ["Event day", "Budget, results, expiry", "Reduce size or stay out"],
        ])) +
      `<div class="note blue">“No trade” is also a position. When there is no clear setup, saving money is earning.</div>`,

    builder:
      sec("What to look at after a test", "A guide to reading the result page",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓<b>Data proof first:</b> source, how many candles, from which date to which date, last price — all written above the result."],
          ["✓The <b>after-charges number</b> is the real one. Before-charges is only for information."],
          ["✓<b>Open the trade list:</b> every trade's buy/sell, charges, final result and reason for closing are in simple English."],
          ["!<b>Look at the trade count:</b> fewer than 100 trades = not evidence, even if the result is green."],
          ["xEven if the result is green, do <b>not use real money</b> — first run the same idea in paper trading."],
        ])}</div>`) +
      sec("The meaning of the risk styles", "",
        table(["Style", "Stop-loss", "Who it is for"], [
          ["Safe", "Small stop, exit quickly", "For learning; protecting capital first"],
          ["Normal", "Medium stop", "Default for a normal test"],
          ["Bold", "Large stop, more room", "Only when data shows a small stop keeps getting hit"],
        ])) +
      sec("Help choosing an idea", "",
        quick([
          ["research", "🔎", "Market Research", "First see whether the market is trending or in a range — then pick an idea."],
          ["backtest", "⚙️", "Backtest", "Compare the ready-made ideas on real data, charges counted."],
          ["paper", "📝", "Paper Trading", "The next step after a test — the actual paper record."],
        ])),

    aiagent:
      sec("What this page actually does", "Honest label, no magic",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓<b>Fixed rules</b> run on real candles: trend (20/50 averages) + RSI are read to suggest an idea. The <b>Nvidia AI chat</b> below explains strategy, risk and charges."],
          ["xIt does <b>not predict profit</b> and does not advise live orders. No AI knows the market's future."],
          ["✓After a suggestion, the work is yours: test it in the Builder, check charges, then run it on paper."],
        ])}</div>`) +
      sec("How the suggestion logic works", "",
        table(["Market shape", "Suggested idea", "Why"], [
          ["Uptrend + cold RSI (&lt;40)", "Buy the dip", "Trend is up, price has fallen a little"],
          ["Uptrend + normal RSI", "Going up — go with it", "Moving with the trend is the cleanest option"],
          ["Downtrend + very cold RSI (&lt;30)", "Calm market fade", "A bounce is possible, but keep the stop-loss strict"],
          ["No clear shape", "Wait", "With no setup, not trading is the right call"],
        ])),

    paper:
      sec("The story of the record", "The truth behind the numbers",
        `<div class="card" style="margin-top:14px">
           <p class="sub" style="font-size:15px">Day 1: <b>${P.firstDay}</b> · Last recorded: <b>${P.lastRecorded}</b> ·
           <b>${P.daysRecorded} of ${P.daysTotal} days</b> · <b>${P.trades} paper trades</b> · <b>${P.won} won (${P.winPct}%)</b> ·
           Net <b class="${P.net >= 0 ? "pos" : "neg"}">${P.net < 0 ? "−" : "+"}₹${Math.abs(P.net).toLocaleString("en-IN")}</b> after charges.</p>
           <p class="sub" style="font-size:15px">Even with a 62% win rate, the net is negative — because the losing trades were larger than the winning trades,
           and charges were deducted on every trade. That is the biggest lesson: <b>not win rate, expectancy is what counts.</b></p>
         </div>`) +
      sec("Daily rules", "The same discipline on paper that is needed with real money", riskTable) +
      sec("The next gates", "Real money only when all of these pass",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓30+ paper trades, <b>positive expectancy</b> after charges"],
          ["✓Worst day within the daily cap"],
          ["✓Sealed holdout passes"],
          ["✓Real option premium recording begins (through a broker token)"],
          ["✓Debit + charges + buffer fit within the capital"],
          ["✓Owner's <b>explicit approval</b> — nothing without it"],
        ])}</div>`),

    markets:
      sec("The meaning of the label", "Delayed data is not called LIVE",
        table(["Label", "When it shows", "Meaning"], [
          ["Delayed", "The market is open, but Yahoo data is delayed", "The price is a little behind — do not treat it as a live tick"],
          ["Market hours (delayed)", "Mon–Fri 09:15–15:30 IST", "The market is open, the data is still delayed"],
          ["Market closed", "Market closed / weekend", "Last session's data, with a timestamp"],
        ])) +
      sec("Chart-reading basics", "",
        cards([
          ["Candle", "Each candle is 5 minutes: open, high, low, close. Green closes up, red closes down."],
          ["Day high / low", "The highest and lowest price of the visible session — a first estimate of support/resistance."],
          ["Post-close padding", "Fake flat bars after 15:30 are removed — the chart shows only what actually happened."],
        ])) +
      `<div class="note blue">A broker token is needed for a real live feed (Upstox Analytics / Kotak Neo).
       Until then, this page honestly shows delayed/last-session data.</div>`,

    profile:
      sec("What a guest account means", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓You are a <b>guest</b> — no login, and no personal data is saved."],
          ["✓Journal and feedback stay only in <b>your browser</b> (localStorage)."],
          ["✓The owner's paper numbers are public because hiding the record is not the purpose of this project."],
          ["xA guest cannot place any order — not real, not even sandbox."],
        ])}</div>`) +
      sec("The owner's plan at a glance", "",
        table(["Item", "Status"], [
          ["Capital plan", "Up to ₹" + D.capitalPlan.toLocaleString("en-IN") + " — options are paper-only at this size"],
          ["Paper record", P.daysRecorded + "/" + P.daysTotal + " days · net " + (P.net < 0 ? "−" : "+") + "₹" + Math.abs(P.net).toLocaleString("en-IN")],
          ["Strategies in repo", D.strategiesInRepo + " YAML strategies"],
          ["Candidates tested", D.candidatesTested.toLocaleString("en-IN") + " — 0 passed"],
          ["Live trading", "🔒 Locked — not without proof + owner approval"],
        ])),

    feedback:
      sec("What good feedback looks like", "Write three things and the job is done",
        steps([
          ["Which page", "Pick the page above — Trading Desk, Builder, Backtest, whichever it is."],
          ["What happened", "In one line: what showed, what should have happened. A screenshot is even better (send it in a message)."],
          ["When it happened", "Was the market open or closed? Were you on a phone or a laptop? This helps find the bug quickly."],
        ])) +
      `<div class="note">Feedback is saved in your browser and can be copied and sent.
       No account is needed, and no personal data is asked for.</div>`,

    live:
      sec("Why live trading is locked", "This is not a weakness, it is the design",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓" + D.candidatesTested.toLocaleString("en-IN") + " candidates were tested — <b>none passed the gates</b>."],
          ["✓The paper record is still <b>negative</b> (" + "−₹" + Math.abs(P.net).toLocaleString("en-IN") + "). Using real money in this state would be wrong."],
          ["✓At ₹" + D.capitalPlan.toLocaleString("en-IN") + " capital, an ATM option lot itself does not fit on a normal day."],
          ["xNo “quick money” shortcut will be found here — stay away from anyone who promises that."],
        ])}</div>`) +
      sec("The path to unlock", "Step by step, no jumps",
        steps([
          ["Collect data", "120+ trading days of real data + real option premium recording. Upstox Analytics Token (free, read-only, 1 year) or Kotak Neo API — the owner connects it, the token never appears in chat or on the page."],
          ["Prove the edge", "Walk-forward + sealed holdout pass, positive expectancy after charges."],
          ["Win on paper", "30+ paper trades, within the cap, with discipline."],
          ["Sandbox rehearsal", "Before any real order: place, modify, cancel, kill-switch in the broker's test environment. Wrong orders must reject, kill switch must work."],
          ["Start small", "When capital grows and proof is there, a defined-risk spread, small size, a daily cap."],
          ["Owner approval", "The last door is always opened by a human, not code. Alerts never place orders — the decision stays with you."],
        ])) +
      sec("The two Upstox routes", "Data is separate, orders are separate",
        table(["Route", "What you get", "Can an order be placed?"], [
          ["Analytics Token", "Live data, option chain — free, read-only, valid 1 year", "No — data only, and that is safe"],
          ["Sandbox", "Fake-money order practice", "Only in the sandbox, not real"],
          ["Live API", "Real orders", "🔒 Off — will not open without proof + owner approval"],
        ])) +
      `<div class="note blue">In this Cloudflare view there is no option-chain page, so nothing here is filled in with a guess. Yahoo sometimes returns delayed NIFTY expiries, but that feed is not wired into this view, and a model-estimated premium is not the actual premium. Until a broker token is connected here, this view shows empty truth, not a filled lie.</div>`,
  };

  /* Second layer for light pages — so every page feels full. */
  const MORE = {
    aiagent: sec("Limits of the agent's decisions", "",
      cards([
        ["Suggestion ≠ signal", "The agent suggests an idea, not an entry signal. Signals come from a tested strategy's rules."],
        ["If data is old", "When the market is closed, the suggestion uses the last session — the page shows the timestamp, it does not hide it."],
        ["Wrong suggestions", "The agent can be wrong. That is why testing and paper trading come first — never straight to real money."],
      ])),
    profile: sec("How to see your progress", "",
      quick([
        ["journal", "📒", "Journal & Report", "Write your trades and lessons here — saved in the browser."],
        ["paper", "📝", "Paper Trading", "The owner's 90-day record — proof of honesty."],
        ["builder", "🧠", "Strategy Builder", "Test your idea and see the result with charges."],
        ["feedback", "💬", "Feedback", "If something looks broken, tell us — that is the biggest help."],
      ])),
    feedback: sec("What you can tell us", "",
      cards([
        ["Bug", "A page did not open, a number looked wrong, a button did not work — tell us everything."],
        ["Idea", "A new page, a new calculator, better-explained text — suggestions are welcome."],
        ["Question", "If something is not clear, ask. Not understanding is the site's shortcoming, not yours."],
      ])),
    live: sec("What to do until then", "Waiting is also work",
      quick([
        ["builder", "🧠", "Test a strategy", "Judge an idea on real data — without a single rupee."],
        ["paper", "📝", "See the paper record", "What discipline looks like, in numbers."],
        ["reality", "🛡️", "Understand charges", "Whoever understands charges has won half the battle."],
        ["how", "🗺️", "Understand the system", "Record → Test → Paper → Decide. This is the path."],
      ])),
  };

  /* Add extra content below every page — the original page stays as it is. */
  Object.keys(window.TA_PAGES).forEach(k => {
    const orig = window.TA_PAGES[k];
    window.TA_PAGES[k] = () => orig() + (EXTRA[k] || "") + (MORE[k] || "");
  });
})();
