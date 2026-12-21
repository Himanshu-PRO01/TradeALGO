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

    dynamic:
      sec("Why the option chain is not showing", "The truth, not an excuse",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓The free data source (Yahoo) simply <b>does not have</b> NIFTY option expiries/premiums."],
          ["xMaking a premium from a model (a Black-Scholes estimate) is not the actual premium — especially wrong at expiry."],
          ["✓That is why this page shows <b>empty truth</b>, not a filled lie."],
        ])}</div>`) +
      sec("What will happen when a token is connected", "",
        steps([
          ["Broker token", "Upstox Analytics Token (free, read-only, 1 year) or Kotak Neo API — the owner will connect it personally, and the token never goes in chat."],
          ["Daily recording", "The option chain for ATM ± 5 strikes will be recorded every day — actual premium, actual time."],
          ["Honest option backtest", "The test will run on recorded premium, not a model estimate. Only then will the truth of an option strategy be known."],
        ])) +
      sec("What to do until then", "",
        quick([
          ["breakeven", "⏳", "Option Breakeven", "Learn premium, breakeven and lot maths now."],
          ["builder", "🧠", "Strategy Builder", "Test index ideas on real candles."],
          ["paper", "📝", "Paper Trading", "See the record of the expiry-week paper challenger."],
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
          ["autotester", "⚙️", "Auto Tester", "4 ideas × 3 risk styles = 12 tests together, with ranking."],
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

    autotester:
      sec("How to read the ranking", "The top one is not always the best",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Look at <b>Final (after charges)</b> and <b>trade count</b> together. Big profit in 3 trades = luck."],
          ["✓Look at the <b>worst fall</b> — how far even a winning strategy can fall in between."],
          ["!<b>Multiple testing:</b> picking the best of 12 tests is easy, but that same best losing next month is also easy."],
          ["✓Put the winner into <b>paper trading</b>. That is the real test."],
        ])}</div>`) +
      sec("Scorecard thinking", "Not only profit, all of this",
        table(["Criterion", "Weight", "Meaning"], [
          ["Out-of-sample expectancy", "30", "Expected real earning after charges"],
          ["Max drawdown", "20", "Is the worst fall within what you can bear?"],
          ["Robustness", "20", "Does the result survive when parameter/regime changes?"],
          ["Sample size", "10", "Are there enough trades to trust the number?"],
          ["Cost sensitivity", "10", "Does the edge survive if charges rise a little?"],
          ["Simplicity", "10", "Will you actually be able to run it every day or not?"],
        ])),

    scanner:
      sec("What the scanner does", "And what it does not do",
        cards([
          ["Does", "Runs 4 ideas on the same real data and ranks them — with trend, momentum and the after-charges result."],
          ["Does not", "Does not predict tomorrow's price. “Today's best” need not be tomorrow's best."],
          ["Old scanner", "It ran on synthetic (made-up) data while claiming it was real — that is why it was removed."],
        ])) +
      sec("After a scan", "",
        steps([
          ["Pick the top idea", "But only after looking at trade count and worst fall."],
          ["Deeper test in the Builder", "Try changing the risk style and see how stable the result is."],
          ["Keep it on paper", "A scan winner does not get real money directly — paper first."],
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

    sandbox:
      sec("What is a sandbox rehearsal", "Practice in the broker's test environment",
        cards([
          ["Purpose", "Place, modify and cancel orders — without real money, on the broker's test system."],
          ["Why it is locked", "It needs the owner's broker login. Account data or orders will never show on the public site."],
          ["Until then", "Practice with fake money in the Practice Room — the same discipline, without a login."],
        ])) +
      sec("Rehearsal checklist", "When the owner runs it, this is verified",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Did the order go with the correct quantity/price?"],
          ["✓Were the stop-loss and target set correctly?"],
          ["✓Does the kill switch work — everything stops in one click?"],
          ["✓Is a wrong order rejected, or does it go through silently?"],
        ])}</div>`),

    upstox:
      sec("The two Upstox routes", "Data is separate, orders are separate",
        table(["Route", "What you get", "Can an order be placed?"], [
          ["Analytics Token", "Live data, option chain — free, read-only, valid 1 year", "No — data only, and that is safe"],
          ["Sandbox", "Fake-money order practice", "Only in the sandbox, not real"],
          ["Live API", "Real orders", "🔒 Off — will not open without proof + owner approval"],
        ])) +
      sec("Token safety", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["x<b>Never send the token in chat</b> — not here, not anywhere."],
          ["✓The token goes only into the server's secret store; it never shows on the page."],
          ["!One account has one Analytics Token — if a new one is created, the old one stops working."],
        ])}</div>`),

    alerts:
      sec("The signal alerts plan", "News on the phone, without staring at the chart",
        cards([
          ["When an alert will come", "When a tested strategy's signal forms — the entry condition is met. Not on every tick, only on a real signal."],
          ["Why it is locked", "An alert needs the owner's phone number and a live feed. Personal information is not kept on the public site."],
          ["What is needed first", "A strategy that passes on paper. Without proof, an alert is only noise."],
        ])) +
      sec("Alert rules", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Limited alerts in a day — too many alerts and you will learn to ignore them."],
          ["✓Every alert includes entry, stop, target and max loss — half information is dangerous."],
          ["xAn alert is not an order. The decision is always a human's, especially with real money."],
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

    tick:
      sec("The difference between simulation and a real feed", "The label is clear, no deception",
        table(["", "This page (simulation)", "Real live feed"], [
          ["Price", "Starts from the real last price, then generated ticks", "Every tick from the exchange"],
          ["Use", "Practice, UI testing, learning", "Signal and order decisions"],
          ["Label", "It says SIMULATION", "Delayed data is not called LIVE"],
        ])) +
      sec("What the tick engine will actually do", "",
        cards([
          ["Record every tick", "Every price change from the broker websocket will be saved with the time."],
          ["Signal check", "The strategy condition is checked on every tick — no waiting for the candle to close."],
          ["Risk guard", "If the daily cap is hit, the engine will stop by itself. The kill switch is always in hand."],
        ])),

    agentlab:
      sec("Three agent profiles", "The same data, three temperaments",
        table(["Agent", "Idea", "Risk", "Temperament"], [
          ["Cautious", "Going up — go with it", "Safe", "Small stop, exit quickly, capital first"],
          ["Balanced", "Buy the dip", "Normal", "The middle path"],
          ["Aggressive", "Breakout", "Bold", "Large stop, big hope, big fall too"],
        ])) +
      sec("What to learn from the simulation", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Which temperament survived in this market shape — and which faced the biggest fall."],
          ["!A simulation winner is <b>not a real winner</b>. This is a learning toy, not evidence."],
          ["✓Real evidence: Builder test + paper record + sealed holdout."],
        ])}</div>`),

    swarm:
      sec("How the swarm votes", "8 small agents, one mood",
        cards([
          ["Trend agents (5)", "5, 10, 20, 30, 50 candle averages — a bullish vote if price is above."],
          ["Momentum agents (3)", "RSI 7, 14, 21 — bullish above 55, bearish below 45."],
          ["Mood", "The side with more votes is the mood. If equal, mixed — meaning no clear signal."],
        ])) +
      `<div class="note">The crowd is often wrong at a turning point. Swarm mood is information, not a prediction.
       A trade decision comes from a tested strategy, not from a vote.</div>`,

    openalgo:
      sec("What the OpenAlgo bridge is", "The door for order routing — closed for now",
        cards([
          ["Job", "To take a strategy's signal to the broker — many brokers through one interface."],
          ["Safety", "The execution flag is OFF by default. Turning the flag on is the owner's decision, only after proof."],
          ["For guests", "Nothing. No order goes anywhere from the public site."],
        ])) +
      sec("Conditions for the door to open", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Paper record has positive expectancy, after charges"],
          ["✓Sandbox rehearsal passes — order, modify, cancel, kill switch all verified"],
          ["✓Check of static IP / SEBI algo rules (for API orders)"],
          ["✓Owner's explicit approval, in writing"],
        ])}</div>`),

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
          ["Collect data", "120+ trading days of real data + real option premium recording."],
          ["Prove the edge", "Walk-forward + sealed holdout pass, positive expectancy after charges."],
          ["Win on paper", "30+ paper trades, within the cap, with discipline."],
          ["Start small", "When capital grows and proof is there, a defined-risk spread, small size, a daily cap."],
          ["Owner approval", "The last door is always opened by a human, not code."],
        ])),
  };

  /* Second layer for light pages — so every page feels full. */
  const MORE = {
    aiagent: sec("Limits of the agent's decisions", "",
      cards([
        ["Suggestion ≠ signal", "The agent suggests an idea, not an entry signal. Signals come from a tested strategy's rules."],
        ["If data is old", "When the market is closed, the suggestion uses the last session — the page shows the timestamp, it does not hide it."],
        ["Wrong suggestions", "The agent can be wrong. That is why testing and paper trading come first — never straight to real money."],
      ])),
    autotester: sec("The meaning of the 12 tests", "4 ideas × 3 risk styles",
      table(["Idea", "Safe", "Normal", "Bold"], [
        ["Going up — go with it", "Small stop", "Medium stop", "Large stop"],
        ["Buy the dip", "Small stop", "Medium stop", "Large stop"],
        ["Breakout", "Small stop", "Medium stop", "Large stop"],
        ["Calm market fade", "Small stop", "Medium stop", "Large stop"],
      ]) + `<div class="note blue">The idea that survives all three risk styles is the strong one.
        One that wins in only one style is often luck.</div>`),
    scanner: sec("How to read the scan numbers", "",
      `<div class="card" style="margin-top:14px">${checks([
        ["✓<b>Won / trades:</b> the proportion of wins. This number alone can deceive."],
        ["✓<b>Final:</b> the total after charges. This is the real ranking."],
        ["✓<b>Worst fall:</b> the worst fall in between — the sleep check."],
        ["!The scan will change daily because the data changes daily. Changing the winner every day is not a strategy, it is wandering."],
      ])}</div>`),
    sandbox: sec("The difference between sandbox and paper", "",
      table(["", "Paper Trading (this site)", "Sandbox Rehearsal"], [
        ["Where the order goes", "Nowhere — the calculation is on the site", "To the broker's test system"],
        ["Login needed", "No", "Yes — the owner's"],
        ["What is learned", "The strategy's result", "The process of placing an order"],
        ["Real money", "No", "No"],
      ])),
    upstox: sec("Steps for the owner", "When a token needs to be connected",
      steps([
        ["Open Developer Apps", "Go to the Analytics section at account.upstox.com/developer/apps."],
        ["Generate the token", "A read-only token is created, valid for 1 year. It has no power to place orders."],
        ["Keep it in the secret store", "The token only in the server secret — never in chat, on a page or in code."],
        ["Recording begins", "The option chain will be recorded daily, then an honest option backtest will be possible."],
      ])),
    alerts: sec("The alert format", "An alert with half information is dangerous",
      `<div class="card" style="margin-top:14px">
         <span class="pill blue">EXAMPLE FORMAT</span>
         <p class="sub" style="font-size:15px">Strategy: Buy the dip · Entry zone: above the signal candle ·
         Stop-loss: decided in advance · Target: decided in advance · Max loss: within the ₹${D.rules.dailyMaxLoss} daily cap ·
         <b>This is an alert, not an order — the decision is yours.</b></p>
         <p class="sub">The above is only an example of the format, not a real signal. A real alert will come only when a strategy passes on paper.</p>
       </div>`),
    openalgo: sec("Kill switch", "The most important button",
      cards([
        ["What it does", "Cancels all open orders and stops new orders in one click. This is what saves you in a panic."],
        ["When it is tested", "In the sandbox rehearsal — before live, again and again."],
        ["For guests", "It is off. Even the kill switch cannot run from the public site, let alone an order."],
      ])),
    tick: sec("Practice drill", "The right use of simulation",
      steps([
        ["Run the simulation", "Watch the price move, but hold your hand back — every move is not a signal."],
        ["State your rule", "“I will buy only when…” — rule first, click later."],
        ["Stop and think", "Watch 10 ticks without doing anything. Patience is the real skill."],
      ])),
    agentlab: sec("The difference between an agent and a human", "",
      `<div class="card" style="margin-top:14px">${checks([
        ["✓An agent <b>does not break rules</b> — it has no fear or greed."],
        ["xAn agent <b>does not understand either</b> — in news, events or a sudden fall, it will do what the rule says."],
        ["✓Lesson: write your rules so clearly that an agent could run them — then follow the same rules yourself."],
      ])}</div>`),
    swarm: sec("The limits of counting votes", "",
      cards([
        ["All agents are alike", "All agents are made from price — so even though their opinions differ, they are based on the same news."],
        ["Turning point", "When the trend changes, old averages are left behind — the swarm turns late."],
        ["Right use", "Treat the mood as atmosphere, not as a signal. A signal comes from a tested strategy."],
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
