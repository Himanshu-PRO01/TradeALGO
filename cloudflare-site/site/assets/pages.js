/* TradeALGO pages — har page yahan hai. Text badalna ho toh yahi file edit karo.
   Numbers assets/data.js se aate hain. */
const D = window.TA_DATA, P = D.paper, TA = window.TA;
const hero = (pill, title, text) => `<div class="hero"><span class="pill green">${pill}</span><h2>${title}</h2><p>${text}</p></div>`;
const card = (h, big, sub, cls = "") => `<div class="card"><h3>${h}</h3><div class="big ${cls}">${big}</div><div class="sub">${sub}</div></div>`;
const paperCards = () => `<div class="grid">
 ${card("Days recorded", `${P.daysRecorded} / ${P.daysTotal}`, `Day 1: ${P.firstDay} · Last: ${P.lastRecorded}`)}
 ${card("Net result", TA.signed(P.net), "After charges. Honest number, not hidden.", P.net >= 0 ? "pos" : "neg")}
 ${card("Paper trades", P.trades, `${P.won} won · ${P.winPct}% win rate`)}
 ${card("Best / worst day", `<span class="pos">${TA.signed(P.bestDay)}</span> <span style="font-size:18px">/</span> <span class="neg">${TA.signed(P.worstDay)}</span>`, `Best ${P.bestDayLabel} · Worst ${P.worstDayLabel}`)}
</div>`;
const locked = (pill, title, text) => hero(pill, title, text) +
 `<div class="card" style="margin-top:16px"><span class="pill red">🔒 LOCKED</span>
  <p class="sub" style="font-size:15px">This section needs the owner's broker login, so it stays locked on the public site. No visitor can see account data or place any order from here. Live orders are OFF.</p></div>`;


/* Compliance checker card — Journal aur Paper dono par. Nvidia coach hai,
   oracle nahi: sirf stated rules vs stated facts, koi prediction nahi. */
const complianceCard = (pre) => `
 <div class="card" style="margin-top:16px"><h3>🛡 Pre-trade rule check (Nvidia AI)</h3>
  <p class="sub" style="font-size:15px">Before a paper trade, check it against your own rules: daily max loss ₹${D.rules.dailyMaxLoss}, profit lock +₹${D.rules.dailyProfitLock}, max 1 trade/day, no expiry-day trades, never average down. This checks rules only — it does <b>not</b> predict the market or promise profit.</p>
  <div class="grid">
   <div class="card"><label>Proposed paper trade<input id="${pre}CompTrade" type="text" placeholder="SENSEX bull put spread, expiry Thursday"></label></div>
   <div class="card"><label>Max loss of this trade (₹)<input id="${pre}CompMaxLoss" type="number" value="100" min="0"></label></div>
   <div class="card"><label>Today's P/L so far (₹)<input id="${pre}CompPnl" type="number" value="0"></label></div>
   <div class="card"><label>Trades already done today<input id="${pre}CompTrades" type="number" value="0" min="0"></label></div>
   <div class="card"><label><input id="${pre}CompExpiry" type="checkbox"> Today is expiry day</label></div>
   <div class="card"><label><input id="${pre}CompAvg" type="checkbox"> This averages down a losing position</label></div>
  </div>
  <button class="btn" id="${pre}CompBtn">Check my rules</button>
  <div id="${pre}CompOut" aria-live="polite"></div>
 </div>`;

window.TA_PAGES = {
desk: () => hero("TRADING DESK", "The tool that tries to talk you OUT of bad trades.", "TradeALGO tests NIFTY strategies on real market data, with brokerage and charges counted, before any real rupee is risked. Most ideas fail after charges — finding that out on paper is the whole point.") + `
 <div class="grid">
  <div class="card"><h3>NIFTY last price</h3><div class="big" id="niftyPrice">—</div><div class="sub" id="niftyMeta"><span class="skeleton" style="display:inline-block;width:140px;height:14px;vertical-align:middle"></span></div></div>
  <div class="card"><h3>Market status</h3><div class="big" id="mktStatus" style="font-size:22px"><span class="skeleton" style="display:inline-block;width:140px;height:14px;vertical-align:middle"></span></div><div class="sub" id="mktAge">Auto-refresh every 60s during market hours</div><div class="sub">Yahoo data is delayed, so it is never labelled LIVE. Outside market hours this is last-session data.</div></div>
  ${card("90-day paper record", TA.signed(P.net), `${P.daysRecorded} of ${P.daysTotal} days · ${P.trades} paper trades · ${P.winPct}% won. Last recorded ${P.lastRecorded}. Source: audit ledger.`, "neg")}
  ${card("Live orders", "🔒 OFF", "This site cannot place real orders. Paper trading only.")}
 </div>
 <div class="card" style="margin-top:16px"><h3>NIFTY chart — real 5-minute candles</h3><div class="chart-wrap"><canvas class="chart" id="deskChart"></canvas></div><div class="sub" id="chartMeta">Loading…</div></div>
 <div class="note">Honest note: the paper record is negative so far. That is exactly why no real money is used yet — a strategy must prove itself on paper first.</div>
 <div class="card" style="margin-top:16px"><h3>Why this site exists — the honest numbers</h3>
  <p class="sub" style="font-size:15px"><b>${D.candidatesTested.toLocaleString("en-IN")} strategy candidates</b> tested in the repo record — <b>0 passed all gates</b>. Separately, the half-hourly simulator has swept about <b>${(D.variantsTested/100000).toFixed(1)} lakh parameter variants</b> (as of ${D.variantsAsOf}) — those are parameter combinations of ideas, not distinct strategies, and still <b>0 sellable edge</b>. The paper record above (${TA.signed(P.net)} over ${P.trades} trades) is shown, not hidden.</p>
  <p class="sub" style="font-size:15px">So this site does not sell signals or winning strategies. It gives you the tools to reject bad ones: a backtester with charges counted, a statistical validator, a pre-trade rule check, and a credit-spread guard. Safety tools stay free. Educational tool, not financial advice; we are not SEBI-registered. Paper only, live orders OFF, no profit guarantee.</p>
  <p style="margin-top:12px"><a class="btn" style="display:inline-block" href="#builder">▶ Test an idea, then validate it</a> <a class="btn ghost" style="display:inline-block" href="#pricing">Free vs Pro ₹199</a></p></div>`,

how: () => hero("HOW TRADEALGO WORKS", "Paper first, proof first", "A simple system: record real market data every day, test ideas on that data with charges counted, paper-trade the best ones, and only think about real money after proof.") + `
 <div class="grid">
  ${card("1 · Record", "Real data", "NIFTY 5-minute candles are recorded every trading day. No invented prices, ever.")}
  ${card("2 · Test", "Charges counted", "Every idea is tested bar by bar. Brokerage, STT, exchange charges and GST are subtracted before calling anything profit.")}
  ${card("3 · Paper trade", "Fake money", "Ideas that survive testing run on paper with a ₹300 daily hard stop. The 90-day record is public on this site.")}
  ${card("4 · Decide", "Owner approval", "Real money needs positive paper expectancy after charges plus the owner's explicit yes. No exceptions.")}
 </div>
 <div class="note">Tested so far: ${D.candidatesTested.toLocaleString("en-IN")} strategy candidates — none passed all gates yet. The simulator has also swept about ${(D.variantsTested/100000).toFixed(1)} lakh parameter variants (as of ${D.variantsAsOf}); variants are parameter combinations, not distinct strategies — the honest headline stays ${D.candidatesTested.toLocaleString("en-IN")} candidates, 0 passed.</div>`,

build: () => hero("HOW TO BUILD A STRATEGY", "Anyone can do this", "Three steps, plain English. No coding needed to test an idea here.") + `
 <div class="grid">
  ${card("Step 1", "Pick an idea", "Going up — go with it · Buy the dip · Breakout · Calm market fade.")}
  ${card("Step 2", "Money & risk", "Choose test money and how big a loss each trade may take before it closes.")}
  ${card("Step 3", "Run the test", "The test runs on real NIFTY data. You see every trade, charges, and the final after-charges result.")}
 </div>
 <p style="margin-top:18px"><a class="btn" style="display:inline-block" href="#builder">▶ Open Strategy Builder</a></p>`,

guide: () => hero("HOW TO USE", "Which page for which task", "Every page on TradeALGO does one job. This guide shows you the right page, in the right order, for the thing you want to do. Read it once — then just use the tools."),

pricing: () => hero("FOR SMALL-CAPITAL F&O TRADERS", "Your strategy might not work after charges. Find out in 2 minutes.", "You have tried strategies and lost money without knowing why. TradeALGO grades any idea 0–5 on real NIFTY data — sample size, out-of-sample, 2× charges, robustness, concentration — so you reject bad ones before they cost you. No signals. No profit guarantee. Just the truth, on paper first.") + `
 <div class="grid">
  <div class="card"><h3>Free — forever</h3><div class="big">₹0</div><div class="sub">Strategy Builder + Validator (fair-use free), credit-spread guard, pre-trade rule check, rationale check, paper record. <b>Safety tools stay free — always.</b></div><p style="margin-top:12px"><a class="btn" style="display:inline-block" href="#builder">▶ Test a strategy — free</a></p></div>
  <div class="card"><h3>Pro — planned</h3><div class="big">₹199<span style="font-size:16px">/month</span></div><div class="sub">Saved strategies + compare view, unlimited validations with history, weekly pattern digest (your mistakes, not market predictions). <b>Not live yet — no payment is taken on this site today.</b></div><p style="margin-top:12px"><button class="btn ghost" id="wlJump">Notify me when Pro launches ↓</button></p></div>
 </div>
 <div class="card" id="proWaitlist" style="margin-top:16px"><h3>Join the Pro waitlist</h3>
  <p class="sub" style="font-size:15px">Pro launches only if enough traders want it. Leave your email to be counted. Honest note: there is no email server yet, so your address is saved <b>only in this browser</b> (localStorage) — nothing is sent anywhere. When a real waitlist opens, this page will say so.</p>
  <div class="grid"><div class="card"><label>Email<input id="wlEmail" type="email" placeholder="you@example.com" autocomplete="email"></label></div></div>
  <button class="btn" id="wlBtn">Count me in</button>
  <div id="wlOut" aria-live="polite"></div>
 </div>
 <div class="note">Proof, not promises: ${D.candidatesTested.toLocaleString("en-IN")} strategy candidates tested — 0 passed all gates. Paper record ${TA.signed(P.net)} over ${P.trades} trades, shown not hidden. Educational tool, not financial advice; we are not SEBI-registered. Paper only, live orders OFF.</div>`,

position: () => hero("POSITION SIZE", "How much can you safely buy?", "Position size = (Capital × Risk %) ÷ distance from entry to stop-loss. This keeps one bad trade from hurting the account.") + `
 <div class="grid">
  <div class="card"><label>Capital (₹)<input id="psCap" type="number" value="5000"></label></div>
  <div class="card"><label>Risk per trade (%)<input id="psRisk" type="number" value="1" step="0.5"></label></div>
  <div class="card"><label>Entry price (₹)<input id="psEntry" type="number" value="25800"></label></div>
  <div class="card"><label>Stop-loss price (₹)<input id="psStop" type="number" value="25700"></label></div>
 </div>
 <button class="btn" id="psBtn">Calculate</button><div id="psOut"></div>
 <div class="note">Rule used here: risk 0.5–1% of capital per trade, never above 2%. With ₹5,000 capital and 1% risk, one trade may lose at most ₹50 — smaller than typical option charges, which is why options stay paper-only at this size.</div>`,

journal: () => hero("JOURNAL & REPORT", "Write every trade down", "Trades you add here are saved only in your own browser (localStorage). Nothing is uploaded.") + `
 <div class="grid">
  <div class="card"><label>Date<input id="jDate" type="date"></label></div>
  <div class="card"><label>Instrument<input id="jInst" type="text" placeholder="NIFTY option / Reliance…"></label></div>
  <div class="card"><label>Profit / loss (₹)<input id="jPnl" type="number" placeholder="-150"></label></div>
  <div class="card"><label>Lesson<input id="jNote" type="text" placeholder="What did you learn?"></label></div>
 </div>
 <button class="btn" id="jAdd">Add to journal</button>
 <div class="card" style="margin-top:16px"><h3>Your journal</h3><div id="jList"><p class="sub">No entries yet.</p></div></div>` + complianceCard("j"),

practice: () => hero("PRACTICE ROOM", "Practice with fake money", `Buy and sell NIFTY units at the real last price. Fake money only — charges of approx ₹${D.chargePerTrade} per round trip are counted so practice feels real.`) + `
 <div class="grid">
  <div class="card"><h3>NIFTY price</h3><div class="big" id="prPrice">—</div><div class="sub" id="prMeta">Loading real data…</div></div>
  <div class="card"><h3>Fake balance</h3><div class="big" id="prBal">₹10,000</div><div class="sub" id="prPos">No open position.</div></div>
 </div>
 <button class="btn" id="prBuy">Buy 1 unit (paper)</button>
 <button class="btn ghost" id="prSell">Sell / close</button>
 <div id="prOut"></div>`,

breakeven: () => hero("OPTION BREAKEVEN & RUIN", "Know the maths before buying options", "An option buyer needs the market to move past the premium paid. Small capital plus daily time decay is how accounts reach zero.") + `
 <div class="grid">
  <div class="card"><label>Spot price<input id="beSpot" type="number" value="25800"></label></div>
  <div class="card"><label>Strike price<input id="beStrike" type="number" value="25800"></label></div>
  <div class="card"><label>Premium per share (₹)<input id="bePrem" type="number" value="90"></label></div>
  <div class="card"><label>Lot size<input id="beLot" type="number" value="65"></label></div>
 </div>
 <button class="btn" id="beBtn">Calculate breakeven</button><div id="beOut"></div>
 <div class="note">At ₹${D.capitalPlan.toLocaleString("en-IN")} capital, one ATM NIFTY lot premium is a large fraction of — or larger than — the whole capital on most days. That is why this plan is paper-only until capital and proof grow.</div>
 <h3 class="step">Credit Spread Guard — paper calculator</h3>
 <p class="sub" style="font-size:15px">Defined-risk credit spreads only. Type the premiums yourself — they are <b>not live prices</b>. The guard checks capital fit, estimated costs, expiry day and the 10:15–11:30 IST entry window. It cannot place orders. Lot sizes checked Dec 2026: NIFTY 65 (Tuesday expiry), SENSEX 20 for Dec 2026 expiries / 25 from Jan 2027 (Thursday expiry) — exchanges revise these, so verify the contract first. Small credit spreads are often rejected by the 15% cost guard — that is the point; try wider widths or a ₹0 brokerage preset to see the impact.</p>
 <div class="grid">
  <div class="card"><label>Instrument<select id="csInst"><option>SENSEX</option><option>NIFTY</option></select></label></div>
  <div class="card"><label>Direction<select id="csDir"><option value="bull_put">Bull put (neutral–bullish)</option><option value="bear_call">Bear call (neutral–bearish)</option></select></label></div>
  <div class="card"><label>Capital (₹)<input id="csCap" type="number" value="10000"></label></div>
  <div class="card"><label>Max capital use (%)<input id="csBuf" type="number" value="70" min="10" max="90"></label></div>
  <div class="card"><label>Short strike<input id="csShortK" type="number" value="82000" step="100"></label></div>
  <div class="card"><label>Long strike<input id="csLongK" type="number" value="81800" step="100"></label></div>
  <div class="card"><label>Short premium (pts, manual)<input id="csShortP" type="number" value="120"></label></div>
  <div class="card"><label>Long premium (pts, manual)<input id="csLongP" type="number" value="70"></label></div>
  <div class="card"><label>Expiry date<input id="csExpiry" type="date"></label></div>
  <div class="card"><label>Broker (options brokerage preset, estimate)<select id="csBroker"><option value="zerodha">Zerodha — ₹20/order</option><option value="angel">Angel One — ₹20/order</option><option value="fyers">Fyers standard — ₹20/order</option><option value="fyers_prime">Fyers Prime — ₹15/order</option><option value="upstox">Upstox — ₹20/order</option><option value="custom">Custom per-order ₹</option></select></label></div>
  <div class="card"><label>Custom brokerage per order (₹)<input id="csBrokerCustom" type="number" value="20" min="0"></label></div>
  <div class="card"><label>Spot for strike suggestion (delayed/manual, not live)<input id="csSpot" type="number" placeholder="Use delayed spot button"></label></div>
 </div>
 <button class="btn ghost" id="csSpotBtn">Use delayed spot → fill strikes</button>
 <div class="sub" id="csSpotMeta" style="margin:8px 0">Spot is delayed (Yahoo) or typed by you — never live. Premiums stay manual.</div>
 <label style="display:block;margin:10px 0"><input type="checkbox" id="csPlanning" style="width:auto;height:auto;vertical-align:middle"> Ignore session checks (planning only, paper) — market hours, entry window and expiry-day checks are skipped; recheck in market hours</label>
 <div id="csFit"></div>
 <button class="btn" id="csBtn">Check spread (paper)</button><div id="csOut"></div>
 <h3 class="step">Rationale check — AI reviews your reason vs the data</h3>
 <p class="sub" style="font-size:15px">Write in your own words <b>why</b> you want this trade. The AI checks whether your stated reason matches the actual NIFTY indicators (SMA20/50, RSI14, day range, last-24-bar trend). It does <b>not</b> predict and does <b>not</b> advise — it just flags when the reason and the data disagree. <b>NIFTY only for now</b> (SENSEX has no candle data here).</p>
 <div class="card" style="margin-top:8px"><label>Why are you taking this trade?<textarea id="csRationale" rows="3" maxlength="400" placeholder="Example: Trend is up (SMA20 &gt; SMA50) and RSI is cooling off — I want to sell a put. Or: feels like it should bounce."></textarea></label>
 <p class="sub" id="csRationaleCount" style="margin-top:6px;font-size:13px">0 / 400</p></div>
 <button class="btn ghost" id="csReasonBtn">Check rationale + rules</button>
 <div id="csReasonOut"></div>
 <h3 class="step">Options spread backtest — modelled premiums</h3>
 <p class="sub" style="font-size:15px"><b>Synthetic/modelled, not real premiums:</b> no historical option price data is available, so premiums are Black-Scholes estimates from real NIFTY spot candles + your IV guess. Estimated costs and slippage counted (cost model is an estimate), entry next bar, out-of-sample = last 40% of trades. A green result here is NOT proof — real premiums differ.</p>
 <div class="grid">
  <div class="card"><label>Direction<select id="obDir"><option value="bull_put">Bull put</option><option value="bear_call">Bear call</option></select></label></div>
  <div class="card"><label>IV guess (%)<input id="obIv" type="number" value="13" min="8" max="30"></label></div>
  <div class="card"><label>OTM steps<input id="obOtm" type="number" value="2" min="1" max="4"></label></div>
  <div class="card"><label>Width steps<input id="obWidth" type="number" value="2" min="1" max="4"></label></div>
 </div>
 <button class="btn" id="obBtn">Run synthetic spread backtest (paper)</button><div id="obOut"></div>
 <div class="note">Costs are estimates (brokerage, STT, exchange, SEBI, stamp, GST, slippage) — your broker's actual charges may differ. Max profit is before costs. No profit is guaranteed; a credit spread can still lose its full max loss.</div>`,

backtest: () => hero("BACKTEST", "Check an idea on past real data", "Real NIFTY 5-minute candles, bar by bar, limit order with price protection (unfilled signals are not counted), no look-ahead, charges and slippage included. Past results do not guarantee future profit.") + `
 <div class="tabs" id="btTabs">
  <button class="sel" data-t="ready">Tested & ready-made</button>
  <button data-t="photo">AI photo-to-strategy</button>
  <button data-t="yaml">Load from configs</button>
 </div>
 <div id="btBody"></div>`,

reality: () => hero("REALITY CHECK", "Charges decide who survives", "Most small strategies die from charges, not from bad ideas. See what trading frequency really costs.") + `
 <div class="grid">
  <div class="card"><label>Trades per day<input id="rcTrades" type="number" value="1" min="1"></label></div>
  <div class="card"><label>Charges per trade (₹)<input id="rcCharge" type="number" value="${D.chargePerTrade}"></label></div>
  <div class="card"><label>Capital (₹)<input id="rcCap" type="number" value="${D.capitalPlan}"></label></div>
 </div>
 <button class="btn" id="rcBtn">Show the real cost</button><div id="rcOut"></div>
 <div class="note">100 trades a day at approx ₹${D.chargePerTrade} charges is about ₹${(100*D.chargePerTrade).toLocaleString("en-IN")} a day in charges alone — more than the whole ₹${D.capitalPlan.toLocaleString("en-IN")} capital. High-frequency mode stays paper-only to measure charges.</div>`,

testlab: () => hero("TEST LAB", "Is the result real, or luck?", "A strategy must survive out-of-sample testing: tuned on old data, judged on data it never saw. Fewer than 100 trades is an anecdote, not proof.") + `
 <div class="grid">
  ${card("Candidates tested", D.candidatesTested.toLocaleString("en-IN"), "Across trend, pullback, breakout, VWAP, expiry-week and more families.")}
  ${card("Passed all gates", "0", "Positive expectancy after charges + enough trades + drawdown within limit. None yet — honestly reported.")}
  ${card("Sealed holdout", "Unopened", "The final 20% of data stays sealed until a candidate passes. Opening it early would leak the answer.")}
  ${card("Next retrain", "120+ days", "Retrain only after 120+ trading days of recorded data plus real option premiums.")}
 </div>
 <button class="btn" id="tlBtn">Run all 5 ideas on real data</button><div id="tlOut"></div>`,

research: () => hero("MARKET RESEARCH", "What is NIFTY doing?", "Trend, momentum and volatility from real 5-minute candles. Facts first, opinion second.") + `
 <div class="grid" id="rsGrid"><div class="card"><h3>Loading real data…</h3><div class="sub">If data cannot load, this page says so. No fake readings.</div></div></div>`,

builder: () => hero("STRATEGY BUILDER", "Build a strategy in 3 easy steps", "Pick an idea, pick your test money and risk, then run the test on real NIFTY 5-minute data. Charges and 2 bps slippage are counted; entry is a limit order with price protection from the signal price — if the next bar never trades at your limit, the signal is unfilled and is not counted as a trade. No fake results — if real data cannot load, no test runs. After the test, use <b>🔬 Validate</b> to run statistical checks + AI coach review — the tool that helps you reject bad strategies before losing money on them.") + `
 <h3 class="step">Step 1 — Pick an idea</h3>
 <div class="choices" id="ideaChoices">
  <button class="card choice sel" data-idea="trend"><b>Going up — go with it</b><span>Buy when the short trend is above the long trend. Sell when it turns down.</span></button>
  <button class="card choice" data-idea="pullback"><b>Buy the dip</b><span>Buy when price falls too fast in an uptrend, sell when it recovers.</span></button>
  <button class="card choice" data-idea="breakout"><b>Breakout</b><span>Buy when price breaks above the recent high with strength.</span></button>
  <button class="card choice" data-idea="fade"><b>Calm market fade</b><span>Buy weakness when the market has fallen too fast and may bounce.</span></button>
  <button class="card choice" data-idea="kalman"><b>Kalman slope flip (research)</b><span>Buy when the Kalman trend slope flips up, sell when it flips down. Unproven challenger — paper only, needs large capital in research sizing (~₹6–7 lakh at 1% risk), not for small capital.</span></button>
 </div>
 <div class="note">Kalman note: research test was 1-hour long/short (95 trades, not proven, 30+ forward paper signals still needed). This website preset is a long-only 5-minute version on the same real delayed data, charges counted. No profit guarantee.</div>
 <h3 class="step">Step 2 — Test money & risk</h3>
 <div class="grid">
  <div class="card"><label>Test money (₹)<input id="capital" type="number" value="10000" min="1000" step="500"></label></div>
  <div class="card"><label>Risk style<select id="risk"><option value="safe">Safe — small stops</option><option value="normal" selected>Normal</option><option value="bold">Bold — bigger stops</option></select></label></div>
 </div>
 <h3 class="step">Step 3 — Run the test</h3>
 <button class="btn" id="runBtn">▶ RUN THE TEST</button>
 <div id="result"></div>`,

aiagent: () => hero("AI STRATEGY AGENT", "Idea suggester + AI chat", "Honest label: the suggester uses fixed rules on real indicator readings. The chat below uses Nvidia AI to explain strategy, risk and charges — it cannot predict profit, and live orders stay OFF.") + `
 <div class="card" style="margin-top:16px"><h3>Current market shape (rule-based)</h3><div id="aiOut"><p class="sub">Loading real data…</p></div></div>
 <div class="card" style="margin-top:16px"><h3>Auto-generate strategy (Nvidia AI)</h3>
  <p class="sub" style="font-size:15px">AI ek defined-risk credit-spread idea banayega, phir capital-fit check + synthetic (modelled-premium) backtest chalega. <b>AI-generated, unproven</b> — paper only, no profit guarantee, live orders OFF.</p>
  <div class="grid">
   <div class="card"><label>Capital (₹)<input id="aiGenCap" type="number" value="10000" min="1000" step="500"></label></div>
   <div class="card"><label>Instrument<select id="aiGenInst"><option>SENSEX</option><option>NIFTY</option></select></label></div>
  </div>
  <button class="btn" id="aiGenBtn">Generate strategy with Nvidia AI</button>
  <div id="aiGenOut" aria-live="polite"></div>
 </div>
 <div class="card" style="margin-top:16px"><h3>Ask AI</h3>
  <label>Your question<textarea id="aiQuestion" maxlength="800" rows="4" placeholder="Example: How much risk should I take with ₹5,000 capital? How are charges counted? You can also ask in Hinglish."></textarea></label>
  <p class="sub" id="aiCount">0 / 800</p>
  <button class="btn" id="aiAskBtn">Ask AI</button>
  <div id="aiAnswer" aria-live="polite"></div>
  <p class="sub" style="margin-top:12px">Nvidia AI · Paper only · Not financial advice. Market data here is delayed, not a live tick. The AI can make mistakes — test in Strategy Builder first, then paper trade. Answers may be in Hinglish if you ask in Hinglish.</p>
 </div>`,

paper: () => hero("PAPER TRADING", "90-day paper record", "Real recorded paper trades from the TradeALGO audit ledger. Fake money, real market prices, charges counted.") + paperCards() + `<div class="note">Last updated: ${P.lastRecorded} · Source: audit ledger. If this date is old, treat the record as stale — no newer result is claimed.</div>` + `
 <div class="card" style="margin-top:16px"><h3>Daily rules</h3>
  <div class="tablewrap"><table>
   <tr><th>Rule</th><th>Limit</th></tr>
   <tr><td>Daily max loss (hard stop)</td><td>₹${D.rules.dailyMaxLoss}</td></tr>
   <tr><td>Daily profit lock</td><td>+₹${D.rules.dailyProfitLock}, then stop</td></tr>
   <tr><td>Expiry day trading</td><td>Never</td></tr>
   <tr><td>Real money</td><td>Only after paper proof + owner approval</td></tr>
  </table></div>
  <p class="sub">Source: TradeALGO audit_logs, last recorded ${P.lastRecorded}. The record continues on trading days.</p></div>` + complianceCard("p"),

live: () => locked("LIVE TRADING", "Live trading", "Real-money trading. Hard-locked in code until paper proof and owner approval."),

markets: () => hero("MARKETS (DELAYED)", "NIFTY right now", "Yahoo data is delayed, so it is never labelled LIVE. Outside market hours this is honest last-session data with its timestamp.") + `
 <div class="grid">
  <div class="card"><h3>NIFTY last price</h3><div class="big" id="lmPrice">—</div><div class="sub" id="lmMeta"><span class="skeleton" style="display:inline-block;width:140px;height:14px;vertical-align:middle"></span></div></div>
  <div class="card"><h3>Day high / low</h3><div class="big" id="lmHL" style="font-size:22px">—</div><div class="sub">From real 5-minute candles.</div></div>
  <div class="card"><h3>Status</h3><div class="big" id="lmStatus" style="font-size:22px"><span class="skeleton" style="display:inline-block;width:140px;height:14px;vertical-align:middle"></span></div><div class="sub" id="lmAge">Auto-refresh every 60s during market hours</div><div class="sub">Market hours: Mon–Fri 09:15–15:30 IST.</div></div>
 </div>
 <div class="card" style="margin-top:16px"><h3>Chart — real 5-minute candles</h3><div class="chart-wrap"><canvas class="chart" id="lmChart"></canvas></div><div class="sub" id="lmChartMeta">Loading…</div></div>
 <button class="btn small ghost" id="lmRefresh">↻ Refresh data</button>`,

profile: () => hero("MY PROFILE", "Guest · Paper account", "You are browsing as a guest. Nothing here can place a real order or touch real money.") + `
 <div class="grid">
  ${card("Owner paper result", TA.signed(P.net), `${P.daysRecorded}/${P.daysTotal} days · ${P.trades} trades · ${P.winPct}% won`, "neg")}
  ${card("Strategies in repo", D.strategiesInRepo, `Tested candidates: ${D.candidatesTested.toLocaleString("en-IN")} — none passed all gates yet.`)}
  ${card("Capital plan", TA.fmtINR(D.capitalPlan), "Paper only at this size. Options need proven expectancy first.")}
  ${card("Safety", "Capital first", "No profit is guaranteed by any strategy. Losses are part of trading.")}
 </div>
 <div class="note">Educational tool, not financial advice. Trading involves risk of loss. For personal decisions, consult a SEBI-registered adviser.</div>`,

feedback: () => hero("FEEDBACK", "Tell us what is broken", "Feedback is saved in your browser and can be copied as a message. No account needed.") + `
 <div class="grid">
  <div class="card"><label>Page<select id="fbPage"><option>Trading Desk</option><option>Strategy Builder</option><option>Backtest</option><option>Paper Trading</option><option>Live Markets</option><option>Other</option></select></label></div>
  <div class="card"><label>Kind<select id="fbKind"><option>Something is wrong</option><option>Idea / improvement</option><option>Question</option></select></label></div>
 </div>
 <div class="card" style="margin-top:14px"><label>Your message<textarea id="fbMsg" rows="4" placeholder="Write simply — what happened, on which page?"></textarea></label></div>
 <button class="btn" id="fbBtn">Save feedback</button><div id="fbOut"></div>`,
};
