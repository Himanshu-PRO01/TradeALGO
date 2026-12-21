/* ============================================================
   TradeALGO — har page ka bharpur content (purani website jaisa)
   Page ka extra text badalna ho toh sirf ye file edit karo.
   Numbers data.js se aate hain — fake number kabhi mat likho.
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
    ["Risk per trade", "0.5–1% of capital (never above 2%)", "Ek bura trade account khatm na kare"],
    ["Daily max loss", `₹${D.rules.dailyMaxLoss} hard stop`, "Bura din chhota rakho, kal phir mauka hai"],
    ["Daily profit lock", `+₹${D.rules.dailyProfitLock}, then stop`, "Jeeta hua paisa wapas market ko mat do"],
    ["Expiry day (Tuesday)", "Never trade", "0DTE theta buyer ko kha jata hai — tested, har variant haara"],
    ["Real money", "Paper proof + owner approval ke baad hi", "Bina proof ke paisa lagana gambling hai"],
  ]);

  const EXTRA = {
    desk:
      sec("Aaj ka plan — 3 step checklist", "Har din yahi order, ulta kabhi nahi",
        steps([
          ["Market dekho", "Upar price aur chart dekho. Yahoo data delayed hai, isliye LIVE label kabhi nahi aata — market khula ho toh Delayed, band ho toh last-session data, timestamp ke saath."],
          ["Idea test karo", "Strategy Builder me ek idea chuno aur real data par test chalao. Charges counted hain, isliye result sach ke kareeb hai."],
          ["Paper par rakho", "Jo idea test me bache, wo paper trading me jata hai. Real paisa tabhi, jab paper record positive expectancy dikhaye."],
        ])) +
      sec("Risk rules", "Ye rules har page par lagu hain", riskTable) +
      sec("Jaldi shuru karo", "",
        quick([
          ["builder", "🧠", "Strategy Builder", "3 easy step me apna pehla test chalao — coding nahi chahiye."],
          ["paper", "📝", "Paper Trading", `${P.daysRecorded}/${P.daysTotal} din ka asal record — ${P.net < 0 ? "abhi negative hai, chhupaya nahi gaya" : "charges ke baad ka sach"}.`],
          ["markets", "📈", "Live Markets", "NIFTY price aur chart, honest Delayed / last-session label ke saath."],
          ["reality", "🛡️", "Reality Check", "Charges kitna khate hain — trade frequency badhane se pehle ye dekho."],
        ])) +
      sec("Data honesty", "Is site ka sabse bada rule",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓<b>Real data only:</b> price aur chart Yahoo Finance delayed/last-session data se aate hain, timestamp ke saath."],
          ["✓<b>Fake number kabhi nahi:</b> data load na ho toh page saaf bolta hai — banaya hua price ya chart kabhi nahi dikhta."],
          ["✓<b>Label jhooth nahi bolta:</b> Yahoo delayed data ko LIVE nahi bola jata; market band ho toh “Market closed · last session” likha aata hai."],
          ["!<b>Paper record negative hai</b> (" + "−₹" + Math.abs(P.net).toLocaleString("en-IN") + ") — isiliye real paisa abhi bilkul nahi."],
        ])}</div>`),

    how:
      sec("Poora system, step by step", "Record → Test → Paper → Decide",
        steps([
          ["Record", "Har trading day NIFTY 5-minute candles record hoti hain. Option premiums ke liye broker token chahiye — bina uske premium invent nahi hota."],
          ["Test", "Har idea bar-by-bar test hota hai: signal jis candle par banta hai, trade uske <b>agle</b> bar par — look-ahead bias nahi."],
          ["Charges", "Brokerage, STT, exchange charges, GST aur slippage — sab katne ke baad jo bache, wahi asal result hai."],
          ["Paper trade", "Test pass karne wala idea 90-day paper record me chalta hai, ₹" + D.rules.dailyMaxLoss + " daily hard stop ke saath."],
          ["Decide", "Real paisa sirf tab, jab paper expectancy charges ke baad positive ho aur owner ki haan mile."],
        ])) +
      sec("Ab tak ka sach", "Numbers audit ledger se, andaza nahi",
        cards([
          ["Candidates tested", `<b>${D.candidatesTested.toLocaleString("en-IN")} strategy candidates</b> test hue — trend, pullback, breakout, VWAP, expiry-week sab families.`],
          ["Passed all gates", "<b>0.</b> Positive expectancy + enough trades + drawdown limit — koi candidate teeno gate ek saath pass nahi kar paya. Ye normal hai."],
          ["Paper record", `<b>${P.daysRecorded}/${P.daysTotal} din, ${P.trades} trades, ${P.winPct}% won,</b> net ${P.net < 0 ? "−" : "+"}₹${Math.abs(P.net).toLocaleString("en-IN")} charges ke baad. Last recorded ${P.lastRecorded}.`],
        ])) +
      sec("Aksar puche jaane wale sawaal", "",
        faq([
          ["Kya ye site real order lagati hai?", "Nahi. Live orders hard-locked hain. Ye site sirf testing aur paper trading ke liye hai — fake money, real data."],
          ["Profit guarantee hai?", "Bilkul nahi. Koi strategy har market me nahi jeet-ti. Is site ka kaam hai jhoothi ummeed ki jagah asal numbers dikhana."],
          ["Data kahan se aata hai?", "Yahoo Finance delayed/last-session candles, timestamp ke saath. Broker token (Upstox/Kotak) judne par live feed aur option chain record hoga."],
          ["Real paisa kab lagega?", "Jab paper record charges ke baad positive expectancy dikhaye, sealed holdout pass ho, aur owner khud haan bole. Usse pehle nahi."],
        ])),

    build:
      sec("Strategy banane ke 5 hisse", "Har achhi strategy me ye paanch cheezein hoti hain",
        steps([
          ["Entry rule", "Kab kharidna hai — ek saaf condition. Example: short trend long trend ke upar jaye."],
          ["Exit rule", "Kab bechna hai — target, trend ulta, ya din khatm (square-off). Bina exit ke strategy adhuri hai."],
          ["Stop-loss", "Galat sabit hone par kitna loss lekar bahar nikalna hai. Ye pehle se tay hota hai, beech me nahi badalta."],
          ["Position size", "Kitna kharidna hai — capital ke 0.5–1% risk ke hisaab se. Position Size page ye hisaab karta hai."],
          ["Test", "Real data par, charges ke saath, out-of-sample. Jo test me haare, wo paper par bhi nahi jata."],
        ])) +
      sec("4 ready-made ideas", "Builder me yahi chaar milte hain",
        cards([
          ["Going up — go with it", "Trend following. Short average long average ke upar ho toh saath chalo, neeche aaye toh bahar."],
          ["Buy the dip", "Uptrend me tez girawat par kharido, recovery par becho. RSI oversold iska signal hai."],
          ["Breakout", "Price recent high todkar upar nikle toh entry. Jhoothe breakout iski sabse badi kamzori hai."],
          ["Calm market fade", "Market zyada gir jaye toh bounce ki ummeed. Girti chhuri pakadna risky hai — stop-loss zaroori."],
        ])) +
      sec("Galtiyan jo sab karte hain", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["x<b>Look-ahead bias:</b> future ki candle dekhkar signal banana. Backtest sundar, asal me zero."],
          ["x<b>Charges bhoolna:</b> charges se pehle profit dikhta hai, baad me gayab. Hamesha charges ke baad wala number dekho."],
          ["x<b>Overfitting:</b> purane data par itna tune karna ki strategy sirf wahi yaad kar le. Naye data par fail."],
          ["x<b>Chhota sample:</b> 10–20 trades ka result kismat ho sakta hai, proof nahi. 100+ trades chahiye."],
          ["✓<b>Sahi tareeka:</b> ek idea, saaf rules, real data, charges, out-of-sample test, phir paper."],
        ])}</div>`),

    position:
      sec("Formula samjho", "Ek line ka hisaab, poora account bachata hai",
        `<div class="card" style="margin-top:14px">
           <div class="big" style="font-size:21px">Quantity = (Capital × Risk %) ÷ |Entry − Stop-loss|</div>
           <p class="sub" style="font-size:14.5px">Example: capital ₹5,000, risk 1% = ₹50 max loss. Entry ₹25,800, stop ₹25,750 — distance 50 points.
           Quantity = 50 ÷ 50 = <b>1 unit</b>. Stop door ho toh quantity khud kam ho jati hai — yahi is formula ki taakat hai.</p>
         </div>`) +
      sec("Capital ke hisaab se risk", "₹5,000 plan ke asal numbers",
        table(["Capital", "1% risk", "2% risk (max)", "Sach"], [
          ["₹1,000", "₹10", "₹20", "Charges hi isse zyada hain — options impossible"],
          ["₹5,000", "₹50", "₹100", "Naked option charges ~₹61 — risk budget se bada"],
          ["₹10,000", "₹100", "₹200", "Debit spread sambhav, phir bhi paper pehle"],
        ])) +
      sec("Rules yaad rakho", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Risk per trade <b>0.5–1%</b>, kabhi 2% se upar nahi."],
          ["✓Saare open trades ka kul risk (portfolio heat) <b>6% se zyada nahi</b>."],
          ["xLoss wale trade me <b>average down mat karo</b> — galti ko bada karna hai."],
          ["xStop-loss ko <b>door mat khiskayo</b>. Stop wahi, jahan pehle tay tha."],
          ["!Quantity 0 aaye toh trade <b>skip</b> karo — ye bhi ek sahi decision hai."],
        ])}</div>`),

    journal:
      sec("Journal me kya likhna hai", "Sirf profit/loss nahi, wajah bhi",
        cards([
          ["Trade se pehle", "Setup kya tha, entry kyun li, stop kahan tha, target kya tha. Ye pehle likho, baad me yaad dhokha deti hai."],
          ["Trade ke baad", "Asal entry/exit, charges, net result. Plan se kitna alag hua — wahi asal seekh hai."],
          ["Galti ka type", "Jaldi entry, stop khiskaya, size bada, badla lene wala trade (revenge), ya sirf variance. Type likho, pattern dikhega."],
        ])) +
      sec("Weekly review checklist", "Har hafte 15 minute",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Win rate, average win, average loss — <b>expectancy</b> nikalo: (Win% × Avg Win) − (Loss% × Avg Loss)."],
          ["✓Kaunsa setup paisa de raha hai, kaunsa kha raha hai — <b>haarnewale ko band karo</b>."],
          ["✓Rule todne wale trades ginno. Process sudharo, outcome ke peeche mat bhago."],
          ["!Ek trade ke baad strategy <b>mat badlo</b>. Kam se kam ~30 trades ka naya saboot chahiye."],
        ])}</div>`) +
      sec("Process vs outcome", "Achha process, bura result = normal variance",
        table(["", "Achha result", "Bura result"], [
          ["<b>Achha process</b>", "Repeat karo", "Normal variance — rules mat badlo"],
          ["<b>Bura process</b>", "Kismat — aadat phir bhi sudharo", "Galti fix karo"],
        ])),

    practice:
      sec("Practice ka sahi tareeka", "Fake money, asal discipline",
        steps([
          ["Plan banao", "Buy dabane se pehle likho: kyun kharid raha hoon, stop kahan hai, target kya hai."],
          ["Ek unit se shuru", "Size chhota rakho. Practice ka maksad seekhna hai, score banana nahi."],
          ["Charges gino", "Har round trip par approx ₹" + D.chargePerTrade + " charges kat-te hain — asal trading me bhi yahi hota hai."],
          ["Journal me likho", "Har practice trade Journal page par darj karo, lesson ke saath."],
        ])) +
      sec("Dhyan do", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["!Price <b>real last price</b> hai — market band ho toh price nahi hilta. Ye bug nahi, sach hai."],
          ["✓Balance fake hai (₹10,000 se shuru) — isiliye galti sasti padti hai. Yahi practice ka fayda hai."],
          ["xPractice me jeetna <b>proof nahi</b> hai. Proof Strategy Builder ke test + paper record se aata hai."],
        ])}</div>`),

    breakeven:
      sec("Option buyer ki asal maths", "Premium, theta aur lot size",
        cards([
          ["Breakeven", "Call buyer ko expiry par strike + premium se upar chahiye, put buyer ko strike − premium se neeche. Charges alag."],
          ["Theta (time decay)", "Har din premium ghista hai, expiry ke din sabse tez. Isiliye expiry-day buying tested hai — har variant haara."],
          ["Lot size 65", "NIFTY ka ek lot 65 units ka hai (Dec 2026 contracts). Premium ₹90 ho toh ek lot = ₹5,850."],
        ])) +
      sec("₹5,000 capital par sach", "ATM lot ka asal kharcha",
        table(["IV (volatility)", "ATM premium / lot", "₹5,000 me fit?"], [
          ["11% (shaant market)", "≈ ₹4,734", "Mushkil se, buffer nahi"],
          ["14% (aam din)", "≈ ₹5,896", "Nahi — capital se bada"],
          ["18% (tez market)", "≈ ₹7,447", "Bilkul nahi"],
        ])) +
      `<div class="note">50-point debit spread ka debit approx ₹1,550 padta hai aur max loss charges ke saath ~₹1,669 —
       ₹5,000 par ye bhi capital ka ek-tihai hai. Isiliye options abhi <b>paper-only</b> hain.
       Pehle proof, phir paisa.</div>` +
      sec("Ruin se bachav", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Buyer ka max loss = premium + charges. Isse zyada nahi ja sakta — ye defined risk hai."],
          ["xFar-OTM saste options lottery hain: delta ~0.19, theta ~45%/din. Sasta matlab achha nahi."],
          ["!Roz ka loss cap ₹" + D.rules.dailyMaxLoss + " — cap lage toh din band, chahe mann kare ya na kare."],
        ])}</div>`),

    backtest:
      sec("Backtest sahi hai ya jhooth — 6 check", "Har result ko in par parkho",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓<b>No look-ahead:</b> signal jis candle par bana, trade agle bar par. Future dekhna mana hai."],
          ["✓<b>Charges included:</b> brokerage + STT + exchange + GST + slippage, sab kata hua."],
          ["✓<b>Out-of-sample:</b> tune purane data par, judge naye data par jo strategy ne kabhi nahi dekha."],
          ["✓<b>Trade count:</b> 100+ trades minimum. Kam matlab kissa, saboot nahi."],
          ["✓<b>Robustness:</b> parameter thoda badlo toh result girna nahi chahiye. Teekha peak = overfit."],
          ["!<b>Multiple testing:</b> 200 variants try karke best chunna kismat chunna hai. Yahan " + D.candidatesTested.toLocaleString("en-IN") + " candidates ka record isiliye rakha hai."],
        ])}</div>`) +
      sec("Result kaise padhein", "",
        cards([
          ["Net after charges", "Sabse pehla number. Charges se pehle wala profit sirf dikhawa hai."],
          ["Win rate akela kuch nahi", "40% win rate 2:1 reward par profitable hai. 90% win rate chhoti jeet + ek badi haar par doobta hai."],
          ["Worst fall (drawdown)", "Sabse buri girwat. Ye tumhari neend aur capital dono tay karta hai."],
          ["Expectancy", "(Win% × Avg Win) − (Loss% × Avg Loss). Positive ho, charges ke baad, tabhi aage badho."],
        ])) +
      sec("Teen tabs ka matlab", "",
        table(["Tab", "Kya hai", "Status"], [
          ["Tested & ready-made", "4 core ideas, wahi engine jo Builder me hai", "Chalta hai — real data"],
          ["AI photo-to-strategy", "Photo se strategy banana", "Owner AI key chahiye — public site par band, fake result nahi"],
          ["Load from configs", D.strategiesInRepo + " YAML strategies GitHub repo me", "Python platform me chalti hain"],
        ])),

    dynamic:
      sec("Option chain kyun nahi dikh raha", "Sach, bahana nahi",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Free data source (Yahoo) ke paas NIFTY option expiries/premiums <b>hain hi nahi</b>."],
          ["xModel se premium banana (Black-Scholes andaza) asal premium nahi hota — expiry par khaas taur par galat."],
          ["✓Isiliye ye page <b>khali sach</b> dikhata hai, bhara hua jhooth nahi."],
        ])}</div>`) +
      sec("Token judne par kya hoga", "",
        steps([
          ["Broker token", "Upstox Analytics Token (free, read-only, 1 saal) ya Kotak Neo API — owner khud jodega, token chat me kabhi nahi."],
          ["Roz recording", "ATM ± 5 strikes ki option chain har din record hogi — asal premium, asal time."],
          ["Honest option backtest", "Recorded premium par test hoga, model ke andaze par nahi. Tabhi option strategy ka sach pata chalega."],
        ])) +
      sec("Tab tak kya karein", "",
        quick([
          ["breakeven", "⏳", "Option Breakeven", "Premium, breakeven aur lot ki maths abhi seekho."],
          ["builder", "🧠", "Strategy Builder", "Index ideas real candles par test karo."],
          ["paper", "📝", "Paper Trading", "Expiry-week paper challenger ka record dekho."],
        ])),

    reality:
      sec("Charges kahan-kahan kat-te hain", "Har trade ka asal bill",
        table(["Charge", "Kis par", "Note"], [
          ["Brokerage", "Per order", "Aam broker ~₹20/order, Kotak Neo ₹10, pehle 30 din ₹0 (verify karke)"],
          ["STT", "Sell side premium par", "Options par 0.15% — broker ise maaf nahi kar sakta"],
          ["Exchange + SEBI fees", "Turnover par", "Chhota, par har trade par lagta hai"],
          ["GST", "Brokerage + fees par 18%", "Broker GST bhi maaf nahi kar sakta"],
          ["Stamp duty", "Buy side par", "Rajya ke hisaab se"],
          ["Slippage / spread", "Bid-ask ka farak", "Option me ye aksar sabse bada chhupa kharcha hai"],
        ])) +
      sec("Frequency ka sach", "",
        cards([
          ["1 trade/din", "Charges ~₹" + D.chargePerTrade + "/din. ₹5,000 capital par sambhalne layak — agar edge asal ho."],
          ["10 trades/din", "Charges ~₹610/din. Roz 12% se zyada sirf break-even ke liye chahiye."],
          ["100 trades/din", "Charges ~₹6,100/din — poore capital se zyada. Ye mode sirf paper par hai, charges naapne ke liye."],
        ])) +
      `<div class="note">SEBI ke studies baar-baar dikhate hain ki zyadatar individual F&amp;O traders paisa haar-te hain.
       Charges aur frequency uski sabse badi wajahon me se hain. Kam trade, saaf setup, bada sabr — yahi bachaav hai.</div>`,

    testlab:
      sec("Validation ka poora system", "Khud ko dhokha dene se bachav",
        steps([
          ["Walk-forward", "Data ko tukdon me baanto: purane par tune, agle par test, phir aage badho. Ek hi test par bharosa nahi."],
          ["Hard gates", "Expectancy positive (charges ke baad) + 100 ke kareeb trades + drawdown limit ke andar. Ek gate fail = candidate fail."],
          ["Sealed holdout", "Aakhri 20% data band rakha hai. Sirf pass hue candidate ke liye ek baar khulega."],
          ["Champion / challenger", "Naya idea pehle paper par champion ko haraaye, tabhi jagah milegi."],
        ])) +
      sec("Ab tak ke experiments", "Record khula hai",
        table(["Run", "Candidates", "Result"], [
          ["Pehla training run", "120", "0 pass — sab net-negative"],
          ["Bada run", "1,000", "0 pass — sirf 26 net-positive, wo bhi 1–2 trade ki kismat"],
          ["Naye signal families", "157", "0 pass — VWAP, opening-range, expiry-week, IV proxy"],
          ["<b>Kul</b>", "<b>" + D.candidatesTested.toLocaleString("en-IN") + "</b>", "<b>0 pass.</b> Isiliye real paisa nahi laga."],
        ])) +
      sec("Decay check", "Live result backtest se alag ho toh?",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Rolling 50 trades ki expectancy negative ho toh strategy <b>pause/review</b>."],
          ["✓Live drawdown backtest ke max drawdown ka ~1.5× ho jaye toh size aadha ya band."],
          ["!Ek haar par rules mat badlo — variance aur decay me farak samjho."],
        ])}</div>`),

    research:
      sec("Indicators kaise padhein", "Ek saath kai indicator = ek hi signal",
        cards([
          ["Trend (20 vs 50 average)", "Short average long ke upar = uptrend. Neeche = downtrend. Trend ke khilaf trade mehenga padta hai."],
          ["RSI 14 (momentum)", "70 ke upar garam, 30 ke neeche thanda. RSI akela signal nahi — trend ke saath padho."],
          ["Session range", "Din ka high-low. Bada range = tez din, chhota range = shaant din. Stop aur target isi se tay hote hain."],
          ["Volume / VWAP", "Index data me volume aksar 0 aata hai — isiliye VWAP yahan bharose layak nahi, aur site use dikhati bhi nahi."],
        ])) +
      sec("Regime pehchano", "Har strategy har mausam me nahi chalti",
        table(["Market", "Pehchan", "Kaunsi soch fit hai"], [
          ["Trending", "Higher high, higher low; averages alag-alag", "Trend following / breakout"],
          ["Range-bound", "Price ek band me ghum raha hai", "Buy the dip / fade"],
          ["High volatility", "Bade candles, bada range", "Chhota size, defined risk, ya no trade"],
          ["Event day", "Budget, result, expiry", "Size kam ya bahar raho"],
        ])) +
      `<div class="note blue">“No trade” bhi ek position hai. Saaf setup na ho toh paisa bachana hi kamai hai.</div>`,

    builder:
      sec("Test ke baad kya dekhein", "Result page padhne ki guide",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓<b>Data proof pehle:</b> source, kitni candles, kaunsi date se kaunsi date, last price — sab result ke upar likha hai."],
          ["✓<b>After charges wala number</b> hi asal hai. Before-charges sirf jaankari ke liye hai."],
          ["✓<b>Trade list kholo:</b> har trade ka buy/sell, charges, final aur band hone ki wajah simple English me hai."],
          ["!<b>Trade count dekho:</b> 100 se kam trades = saboot nahi, chahe result hara hi kyun na ho."],
          ["xResult hara ho toh bhi <b>real paisa mat lagao</b> — pehle paper trading me wahi idea chalao."],
        ])}</div>`) +
      sec("Risk style ka matlab", "",
        table(["Style", "Stop-loss", "Kiske liye"], [
          ["Safe", "Chhota stop, jaldi bahar", "Seekhne ke liye, capital bachana pehle"],
          ["Normal", "Beech ka stop", "Aam test ke liye default"],
          ["Bold", "Bada stop, zyada saans", "Sirf jab data dikhaye ki chhota stop baar-baar kat raha hai"],
        ])) +
      sec("Idea chunne me madad", "",
        quick([
          ["research", "🔎", "Market Research", "Pehle dekho market trending hai ya range me — phir idea chuno."],
          ["autotester", "⚙️", "Auto Tester", "4 ideas × 3 risk = 12 test ek saath, ranking ke saath."],
          ["paper", "📝", "Paper Trading", "Test ke baad ka agla kadam — asal paper record."],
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
      sec("Ranking kaise padhein", "Upar wala hamesha best nahi hota",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓<b>Final (after charges)</b> aur <b>trade count</b> ek saath dekho. 3 trades me bada profit = kismat."],
          ["✓<b>Worst fall</b> dekho — jeetne wali strategy bhi beech me kitna gira sakti hai."],
          ["!<b>Multiple testing:</b> 12 test me se best chunna aasan hai, par wahi best agle mahine haarna bhi aasan hai."],
          ["✓Jeetne wale ko <b>paper trading</b> me daalo. Wahi asal imtihan hai."],
        ])}</div>`) +
      sec("Scorecard soch", "Sirf profit nahi, ye sab",
        table(["Criterion", "Weight", "Matlab"], [
          ["Out-of-sample expectancy", "30", "Charges ke baad asal kamai ki ummeed"],
          ["Max drawdown", "20", "Sabse buri girwat bardasht ke andar hai?"],
          ["Robustness", "20", "Parameter/regime badle toh result bachta hai?"],
          ["Sample size", "10", "Trades itne hain ki number par bharosa ho?"],
          ["Cost sensitivity", "10", "Charges thode badhein toh edge bachta hai?"],
          ["Simplicity", "10", "Roz asal me chala paoge ya nahi?"],
        ])),

    scanner:
      sec("Scanner kya karta hai", "Aur kya nahi karta",
        cards([
          ["Karta hai", "4 ideas ko ek hi real data par chalakar rank karta hai — trend, momentum aur after-charges result ke saath."],
          ["Nahi karta", "Kal ka price predict nahi karta. “Aaj ka best” kal ka best ho, ye zaroori nahi."],
          ["Purana scanner", "Synthetic (banaye hue) data par chalta tha jabki real ka daava karta tha — isiliye hata diya gaya."],
        ])) +
      sec("Scan ke baad", "",
        steps([
          ["Top idea chuno", "Par trade count aur worst fall dekhkar."],
          ["Builder me gehra test", "Risk style badal-badal kar dekho, result kitna stable hai."],
          ["Paper par rakho", "Scan ka winner seedha real paisa nahi paata — pehle paper."],
        ])),

    paper:
      sec("Record ki kahani", "Numbers ke peeche ka sach",
        `<div class="card" style="margin-top:14px">
           <p class="sub" style="font-size:15px">Day 1: <b>${P.firstDay}</b> · Last recorded: <b>${P.lastRecorded}</b> ·
           <b>${P.daysRecorded} of ${P.daysTotal} days</b> · <b>${P.trades} paper trades</b> · <b>${P.won} won (${P.winPct}%)</b> ·
           Net <b class="${P.net >= 0 ? "pos" : "neg"}">${P.net < 0 ? "−" : "+"}₹${Math.abs(P.net).toLocaleString("en-IN")}</b> charges ke baad.</p>
           <p class="sub" style="font-size:15px">Win rate 62% hone ke baad bhi net negative hai — kyunki haarne wale trades jeetne walon se bade the,
           aur charges har trade par kate. Yahi sabse badi seekh hai: <b>win rate nahi, expectancy matter karti hai.</b></p>
         </div>`) +
      sec("Daily rules", "Paper par bhi wahi discipline jo real par chahiye", riskTable) +
      sec("Aage ke gates", "Real paisa tabhi, jab ye sab pass hon",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓30+ paper trades, charges ke baad <b>positive expectancy</b>"],
          ["✓Sabse bura din daily cap ke andar"],
          ["✓Sealed holdout pass"],
          ["✓Real option premium recording shuru (broker token se)"],
          ["✓Debit + charges + buffer capital me fit"],
          ["✓Owner ki <b>explicit haan</b> — bina uske kuch nahi"],
        ])}</div>`),

    sandbox:
      sec("Sandbox rehearsal kya hota hai", "Broker ke test mahol me practice",
        cards([
          ["Maksad", "Order lagana, modify karna, cancel karna — bina real paise ke, broker ke test system par."],
          ["Kyun locked hai", "Isme owner ka broker login lagta hai. Public site par account data ya order kabhi nahi dikhega."],
          ["Tab tak", "Practice Room me fake-money practice karo — wahi discipline, bina login ke."],
        ])) +
      sec("Rehearsal checklist", "Jab owner chalaye toh ye verify hota hai",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Order sahi quantity/price par gaya?"],
          ["✓Stop-loss aur target sahi lage?"],
          ["✓Kill switch kaam karta hai — ek click me sab band?"],
          ["✓Galat order reject hota hai ya chup-chaap lag jata hai?"],
        ])}</div>`),

    upstox:
      sec("Upstox ke do raaste", "Data alag, order alag",
        table(["Route", "Kya milta hai", "Order lag sakta hai?"], [
          ["Analytics Token", "Live data, option chain — free, read-only, 1 saal valid", "Nahi — sirf data, yahi surakshit hai"],
          ["Sandbox", "Fake-money order practice", "Sirf sandbox me, real nahi"],
          ["Live API", "Real orders", "🔒 Band hai — proof + owner approval ke bina nahi khulega"],
        ])) +
      sec("Token suraksha", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["xToken <b>chat me kabhi mat bhejo</b> — na yahan, na kahin."],
          ["✓Token sirf server ke secret store me jata hai, page par kabhi nahi dikhta."],
          ["!Ek account par ek Analytics Token hota hai — naya banaya toh purana band ho jata hai."],
        ])}</div>`),

    alerts:
      sec("Signal alerts ka plan", "Phone par khabar, bina chart ghure",
        cards([
          ["Kab aayega alert", "Jab tested strategy ka signal bane — entry condition poori ho. Har tick par nahi, sirf asal signal par."],
          ["Kyun locked hai", "Alert ke liye owner ka phone number aur live feed chahiye. Public site par personal jaankari nahi rakhi jati."],
          ["Pehle kya chahiye", "Ek strategy jo paper par pass ho. Bina proof ke alert sirf shor hai."],
        ])) +
      sec("Alert ke rules", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Ek din me simit alerts — zyada alert matlab ignore karna seekh jaoge."],
          ["✓Har alert me entry, stop, target aur max loss — aadhi jaankari khatarnak hai."],
          ["xAlert = order nahi. Faisla hamesha insaan ka, khaaskar real paise par."],
        ])}</div>`),

    markets:
      sec("Label ka matlab", "Delayed data ko LIVE nahi bolte",
        table(["Label", "Kab dikhta hai", "Matlab"], [
          ["Delayed", "Market khula hai, par Yahoo data delayed hai", "Price thoda peeche ka hai — isey live tick mat samjho"],
          ["Market hours (delayed)", "Mon–Fri 09:15–15:30 IST", "Market khula hai, data phir bhi delayed hai"],
          ["Market closed", "Market band / weekend", "Last session ka data, timestamp ke saath"],
        ])) +
      sec("Chart padhne ki basics", "",
        cards([
          ["Candle", "Har candle 5 minute ki hai: open, high, low, close. Hara band upar, laal band neeche."],
          ["Day high / low", "Dikh rahe session ki sabse unchi aur neechi price — support/resistance ka pehla andaza."],
          ["Post-close padding", "15:30 ke baad ke nakli flat bars hataye jate hain — chart wahi dikhata hai jo asal me hua."],
        ])) +
      `<div class="note blue">Asli live feed ke liye broker token chahiye (Upstox Analytics / Kotak Neo).
       Tab tak ye page delayed/last-session data imaandari se dikhata hai.</div>`,

    profile:
      sec("Guest account ka matlab", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Tum <b>guest</b> ho — koi login nahi, koi personal data save nahi hota."],
          ["✓Journal aur feedback sirf <b>tumhare browser</b> me rehte hain (localStorage)."],
          ["✓Owner ke paper numbers public hain kyunki record chhupana is project ka maksad nahi hai."],
          ["xGuest koi order nahi laga sakta — real toh door, sandbox bhi nahi."],
        ])}</div>`) +
      sec("Owner ka plan ek nazar me", "",
        table(["Cheez", "Status"], [
          ["Capital plan", "₹" + D.capitalPlan.toLocaleString("en-IN") + " tak — options paper-only is size par"],
          ["Paper record", P.daysRecorded + "/" + P.daysTotal + " din · net " + (P.net < 0 ? "−" : "+") + "₹" + Math.abs(P.net).toLocaleString("en-IN")],
          ["Strategies in repo", D.strategiesInRepo + " YAML strategies"],
          ["Candidates tested", D.candidatesTested.toLocaleString("en-IN") + " — 0 pass"],
          ["Live trading", "🔒 Locked — proof + owner approval ke bina nahi"],
        ])),

    feedback:
      sec("Achha feedback kaisa hota hai", "Teen cheezein likho, kaam ho gaya",
        steps([
          ["Kaunsi page", "Upar page chuno — Trading Desk, Builder, Backtest, jo bhi ho."],
          ["Kya hua", "Ek line me: kya dikha, kya hona chahiye tha. Screenshot ho toh aur achha (message me bhejo)."],
          ["Kab hua", "Market khula tha ya band? Phone par the ya laptop par? Isse bug jaldi milta hai."],
        ])) +
      `<div class="note">Feedback tumhare browser me save hota hai aur copy karke bheja ja sakta hai.
       Koi account nahi chahiye, koi personal data nahi manga jata.</div>`,

    tick:
      sec("Simulation aur asal feed me farak", "Label saaf hai, dhokha nahi",
        table(["", "Ye page (simulation)", "Asal live feed"], [
          ["Price", "Real last price se shuru, phir generated ticks", "Exchange se har tick"],
          ["Kaam", "Practice, UI test, seekhna", "Signal aur order ke faisle"],
          ["Label", "SIMULATION likha hai", "Delayed data ko LIVE nahi bolte"],
        ])) +
      sec("Tick engine asal me kya karega", "",
        cards([
          ["Har tick record", "Broker websocket se aane wala har price change samay ke saath save hoga."],
          ["Signal check", "Har tick par strategy ki condition check — candle band hone ka intezaar nahi."],
          ["Risk guard", "Daily cap lage toh engine khud ruk jayega. Kill switch hamesha haath me."],
        ])),

    agentlab:
      sec("Teen agent profiles", "Ek hi data, teen swabhav",
        table(["Agent", "Idea", "Risk", "Swabhav"], [
          ["Cautious", "Going up — go with it", "Safe", "Chhota stop, jaldi bahar, capital pehle"],
          ["Balanced", "Buy the dip", "Normal", "Beech ka raasta"],
          ["Aggressive", "Breakout", "Bold", "Bada stop, badi ummeed, badi girwat bhi"],
        ])) +
      sec("Simulation se kya seekhein", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Kaunsa swabhav is market shape me bacha — aur kisne sabse zyada girawat jheli."],
          ["!Simulation ka winner <b>asal winner nahi</b> hota. Ye seekhne ka khilona hai, saboot nahi."],
          ["✓Asal saboot: Builder test + paper record + sealed holdout."],
        ])}</div>`),

    swarm:
      sec("Swarm kaise vote karta hai", "8 chhote agent, ek mood",
        cards([
          ["Trend agents (5)", "5, 10, 20, 30, 50 candle averages — price upar hai toh bullish vote."],
          ["Momentum agents (3)", "RSI 7, 14, 21 — 55 ke upar bullish, 45 ke neeche bearish."],
          ["Mood", "Zyada vote jis taraf, wahi mood. Barabar ho toh mixed — matlab saaf signal nahi."],
        ])) +
      `<div class="note">Bheed aksar turning point par galat hoti hai. Swarm mood jaankari hai, bhavishyavani nahi.
       Trade ka faisla tested strategy se hota hai, vote se nahi.</div>`,

    openalgo:
      sec("OpenAlgo bridge kya hai", "Order routing ka darwaza — abhi band",
        cards([
          ["Kaam", "Strategy ke signal ko broker tak pahunchana — ek hi interface se kai broker."],
          ["Suraksha", "Execution flag default OFF hai. Flag on karna owner ka faisla hai, proof ke baad hi."],
          ["Guest ke liye", "Kuch nahi. Public site se koi order kahin nahi jata."],
        ])) +
      sec("Darwaza khulne ki shartein", "",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓Paper record positive expectancy, charges ke baad"],
          ["✓Sandbox rehearsal pass — order, modify, cancel, kill switch sab verified"],
          ["✓Static IP / SEBI algo rules ki jaanch (API orders ke liye)"],
          ["✓Owner ki explicit haan, likhit me"],
        ])}</div>`),

    live:
      sec("Live trading kyun locked hai", "Ye kamzori nahi, design hai",
        `<div class="card" style="margin-top:14px">${checks([
          ["✓" + D.candidatesTested.toLocaleString("en-IN") + " candidates test hue — <b>koi gate pass nahi</b> kar paya."],
          ["✓Paper record abhi <b>negative</b> hai (" + "−₹" + Math.abs(P.net).toLocaleString("en-IN") + "). Is haal me real paisa lagana galat hoga."],
          ["✓₹" + D.capitalPlan.toLocaleString("en-IN") + " capital par ATM option lot hi fit nahi hota aam din me."],
          ["x“Jaldi paisa” wala koi shortcut yahan nahi milega — jo ye vaada kare, usse bacho."],
        ])}</div>`) +
      sec("Unlock ka raasta", "Kadamm-dar-kadam, koi chhalang nahi",
        steps([
          ["Data jama karo", "120+ trading days ka real data + real option premium recording."],
          ["Edge saabit karo", "Walk-forward + sealed holdout pass, charges ke baad positive expectancy."],
          ["Paper par jeeto", "30+ paper trades, cap ke andar, discipline ke saath."],
          ["Chhota shuru karo", "Capital badhe aur proof mile toh defined-risk spread, chhota size, roz ka cap."],
          ["Owner ki haan", "Aakhri darwaza hamesha insaan kholta hai, code nahi."],
        ])),
  };

  /* Halke pages ke liye dusri parat — taaki har page bharpur lage. */
  const MORE = {
    aiagent: sec("Limits of the agent's decisions", "",
      cards([
        ["Suggestion ≠ signal", "The agent suggests an idea, not an entry signal. Signals come from a tested strategy's rules."],
        ["If data is old", "When the market is closed, the suggestion uses the last session — the page shows the timestamp, it does not hide it."],
        ["Wrong suggestions", "The agent can be wrong. That is why testing and paper trading come first — never straight to real money."],
      ])),
    autotester: sec("12 test ka matlab", "4 ideas × 3 risk styles",
      table(["Idea", "Safe", "Normal", "Bold"], [
        ["Going up — go with it", "Chhota stop", "Beech ka stop", "Bada stop"],
        ["Buy the dip", "Chhota stop", "Beech ka stop", "Bada stop"],
        ["Breakout", "Chhota stop", "Beech ka stop", "Bada stop"],
        ["Calm market fade", "Chhota stop", "Beech ka stop", "Bada stop"],
      ]) + `<div class="note blue">Teeno risk style me jo idea bache, wahi mazboot hai.
        Sirf ek style me jeetne wala aksar kismat hota hai.</div>`),
    scanner: sec("Scan ke number kaise padhein", "",
      `<div class="card" style="margin-top:14px">${checks([
        ["✓<b>Won / trades:</b> jeet ka anupaat. Akela ye number dhokha de sakta hai."],
        ["✓<b>Final:</b> charges ke baad ka kul. Yahi asal ranking hai."],
        ["✓<b>Worst fall:</b> beech me sabse buri girwat — neend ka hisaab."],
        ["!Scan roz badlega kyunki data roz badalta hai. Roz winner badalna strategy nahi, bhatakna hai."],
      ])}</div>`),
    sandbox: sec("Sandbox aur paper me farak", "",
      table(["", "Paper Trading (ye site)", "Sandbox Rehearsal"], [
        ["Order kahan jata hai", "Kahin nahi — hisaab site par", "Broker ke test system par"],
        ["Login chahiye", "Nahi", "Haan — owner ka"],
        ["Kya seekhte hain", "Strategy ka result", "Order lagane ki prakriya"],
        ["Real paisa", "Nahi", "Nahi"],
      ])),
    upstox: sec("Owner ke liye steps", "Jab token jodna ho",
      steps([
        ["Developer Apps kholo", "account.upstox.com/developer/apps par Analytics section me jao."],
        ["Token generate karo", "Read-only token banta hai, 1 saal valid. Order lagane ki taakat isme nahi hoti."],
        ["Secret store me rakho", "Token sirf server secret me — chat, page ya code me kabhi nahi."],
        ["Recording shuru", "Option chain roz record hogi, phir honest option backtest mumkin hoga."],
      ])),
    alerts: sec("Alert ka format", "Aadhi jaankari wala alert khatarnak hai",
      `<div class="card" style="margin-top:14px">
         <span class="pill blue">EXAMPLE FORMAT</span>
         <p class="sub" style="font-size:15px">Strategy: Buy the dip · Entry zone: signal candle ke upar ·
         Stop-loss: pehle se tay · Target: pehle se tay · Max loss: ₹${D.rules.dailyMaxLoss} daily cap ke andar ·
         <b>Ye alert hai, order nahi — faisla tumhara.</b></p>
         <p class="sub">Upar wala sirf format ka example hai, koi asal signal nahi. Asal alert tabhi aayega jab strategy paper par pass hogi.</p>
       </div>`),
    openalgo: sec("Kill switch", "Sabse zaroori button",
      cards([
        ["Kya karta hai", "Ek click me saare open order cancel aur naye order band. Ghabrahat me yahi bachata hai."],
        ["Kab test hota hai", "Sandbox rehearsal me — live se pehle, baar-baar."],
        ["Guest ke liye", "Band hai. Public site se kill switch bhi nahi chal sakta, order toh door ki baat hai."],
      ])),
    tick: sec("Practice drill", "Simulation ka sahi istemal",
      steps([
        ["Simulation chalao", "Price hilta dekho, par haath roko — har hilna signal nahi hota."],
        ["Apna rule bolo", "“Main tabhi kharidunga jab…” — rule pehle, click baad me."],
        ["Ruko aur socho", "10 tick bina kuch kiye dekho. Sabr hi asal skill hai."],
      ])),
    agentlab: sec("Agent aur insaan me farak", "",
      `<div class="card" style="margin-top:14px">${checks([
        ["✓Agent <b>rule nahi todta</b> — darr aur lalach uske paas nahi hai."],
        ["xAgent <b>samajhta bhi nahi</b> — khabar, event, achanak girawat me wo wahi karega jo rule kehta hai."],
        ["✓Seekh: apne rules itne saaf likho ki agent chala sake — phir khud bhi wahi follow karo."],
      ])}</div>`),
    swarm: sec("Vote ginne ki seema", "",
      cards([
        ["Sab agent ek jaise", "Saare agent price se bane hain — isiliye unki raay alag-alag hote hue bhi ek hi khabar par hai."],
        ["Turning point", "Trend badalne par purane average peeche reh jate hain — swarm der se palat-ta hai."],
        ["Sahi istemal", "Mood ko mahaul samjho, signal mat samjho. Signal tested strategy se aata hai."],
      ])),
    profile: sec("Apni progress kaise dekho", "",
      quick([
        ["journal", "📒", "Journal & Report", "Apne trades aur lessons yahan likho — browser me save rehta hai."],
        ["paper", "📝", "Paper Trading", "Owner ka 90-day record — imaandari ka saboot."],
        ["builder", "🧠", "Strategy Builder", "Apna idea test karo, result charges ke saath dekho."],
        ["feedback", "💬", "Feedback", "Kuch toota dikhe toh batao — wahi sabse badi madad hai."],
      ])),
    feedback: sec("Kya-kya bata sakte ho", "",
      cards([
        ["Bug", "Page khula nahi, number galat laga, button kaam nahi kiya — sab batao."],
        ["Idea", "Naya page, naya calculator, behtar samjhaya hua text — sujhav swagat hai."],
        ["Sawaal", "Koi cheez samajh na aaye toh poochho. Samajh na aana site ki kami hai, tumhari nahi."],
      ])),
    live: sec("Tab tak kya karein", "Intezaar bhi kaam hai",
      quick([
        ["builder", "🧠", "Strategy test karo", "Real data par idea parkho — bina ek rupaye ke."],
        ["paper", "📝", "Paper record dekho", "Discipline kaisa dikhta hai, numbers me."],
        ["reality", "🛡️", "Charges samjho", "Jo charges samajh gaya, wo aadhi ladai jeet gaya."],
        ["how", "🗺️", "System samjho", "Record → Test → Paper → Decide. Yahi raasta hai."],
      ])),
  };

  /* Har page ke neeche extra content jod do — asal page waisa ka waisa rehta hai. */
  Object.keys(window.TA_PAGES).forEach(k => {
    const orig = window.TA_PAGES[k];
    window.TA_PAGES[k] = () => orig() + (EXTRA[k] || "") + (MORE[k] || "");
  });
})();
