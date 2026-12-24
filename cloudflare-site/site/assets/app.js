/* TradeALGO app — router + page buttons. Naya page jodna ho:
   1) index.html sidebar me link, 2) pages.js me page, 3) yahan bind (agar button hai). */
const $ = id => document.getElementById(id);
const NAV = ["how","build","desk","position","journal","practice","breakeven","backtest","dynamic","reality","testlab","research","builder","aiagent","autotester","scanner","memebot","paper","sandbox","upstox","alerts","markets","profile","feedback","tick","agentlab","swarm","openalgo","live"];
let tickTimer = null;
const INFO_PAGES = ["how","build","dynamic","paper","sandbox","upstox","alerts","profile","openalgo","live","memebot"];
const DO_THIS = {
 desk:"Start here: <b>1)</b> Test an idea in Strategy Builder <b>2)</b> See the Paper Trading record <b>3)</b> Ask the AI Agent a question. The price and chart below are for viewing only.",
 how:"Info page — just read. There is nothing to run here.",
 build:"Info page — read this, then open Strategy Builder.",
 position:"Enter the numbers, then press <b>Calculate</b>.",
 journal:"Enter the trade details, then press <b>Add to journal</b>.",
 practice:"Press <b>Buy</b> to open a paper position, press <b>Sell</b> to close it.",
 breakeven:"Enter the numbers, then press <b>Calculate breakeven</b>.",
 backtest:"Pick a tab, then press <b>run all 4</b> — the result is shown after charges.",
 dynamic:"Info page — understand the truth about option premiums. No trading happens here.",
 reality:"Enter trades per day, then press the button — see the true cost of charges.",
 testlab:"Press the button — every idea is tested on real data.",
 research:"Nothing to do — the market condition loads by itself. Just read.",
 builder:"<b>Step 1</b> pick an idea, <b>Step 2</b> money and risk, <b>Step 3</b> press <b>RUN THE TEST</b>.",
 aiagent:"Write your question, then press <b>Ask AI</b>. Answers may be in Hinglish if you ask in Hinglish.",
 autotester:"Press the button — every idea is tested at every risk level.",
 scanner:"Press the button — ideas are shown ranked.",
 memebot:"Info / UI preview — the bot is not built yet, so the buttons are disabled.",
 paper:"Info page — read the 90-day paper record. No trading happens here.",
 sandbox:"Locked info page — owner login is required. You do not need to do anything.",
 upstox:"Locked info page — owner login is required. You do not need to do anything.",
 alerts:"Locked info page — owner login is required. You do not need to do anything.",
 markets:"Nothing to do — the price and chart load by themselves. Press Refresh for the latest data.",
 profile:"Info page — read your paper record and plan.",
 feedback:"Pick a page, write your message, then press the button.",
 tick:"Press <b>Start simulation</b> — these are practice ticks, not real prices.",
 agentlab:"Press the button — 3 agents are tested on real data.",
 swarm:"Press the button — see the market mood. This is not a prediction.",
 openalgo:"Locked info page — a live order can never be sent from here.",
 live:"Locked — live trading is off. Paper trading only."
};
document.querySelectorAll("#nav a").forEach(a=>{
  const info = INFO_PAGES.includes(a.dataset.p);
  a.insertAdjacentHTML("beforeend", `<span class="nav-badge ${info?"info":"work"}">${info?"INFO":"WORKING"}</span>`);
});


function route() {
  let h = (location.hash || "#desk").slice(1);
  if (!NAV.includes(h)) h = "desk";
  if (tickTimer) { clearInterval(tickTimer); tickTimer = null; }
  $("page").innerHTML = `<div class="do-this"><span class="nav-badge ${INFO_PAGES.includes(h)?"info":"work"}">${INFO_PAGES.includes(h)?"INFO PAGE":"WORKING TOOL"}</span><span>${DO_THIS[h]||""}</span></div>`
    + `<div class="page-video"><div class="pv-head">▶ Watch: how this page works <span>(16 sec, English voice)</span></div><video id="pageVideo" controls preload="none" playsinline></video></div>`
    + window.TA_PAGES[h]();
  loadPageVideo(h);
  document.querySelectorAll("#nav a").forEach(a => a.classList.toggle("active", a.dataset.p === h));
  document.body.classList.remove("side-open");
  window.scrollTo(0, 0);
  (BIND[h] || (() => {}))();
}
addEventListener("hashchange", route);

/* Page explainer video: one small data file per page, loaded only when opened. */
function loadPageVideo(h) {
  const v = $("pageVideo"); if (!v) return;
  const s = document.createElement("script");
  s.src = `assets/videos/${h}.js`;
  s.onload = () => {
    if (window.TA_VIDEO && window.TA_VIDEO.id === h && document.body.contains(v)) {
      v.poster = window.TA_VIDEO.poster; v.src = window.TA_VIDEO.src;
    }
  };
  s.onerror = () => { const box = v.closest(".page-video"); if (box) box.style.display = "none"; };
  document.head.appendChild(s);
}

async function priceInto(priceId, metaId, statusId) {
  try {
    const cs = await TA.loadData(), last = cs[cs.length - 1];
    const open = TA.marketOpen();
    $(priceId).textContent = TA.fmtINR(last.c, 2);
    $(metaId).textContent = (open ? "Delayed · " : "Last session / delayed · ") + TA.fmtTime(last.t) + " IST · " + TA.source;
    if (statusId) $(statusId).textContent = open ? "Market hours (delayed)" : "Market closed";
    return cs;
  } catch (e) {
    if ($(metaId)) $(metaId).textContent = "Real data could not load right now. No fake price is shown.";
    if (statusId && $(statusId)) $(statusId).textContent = TA.marketOpen() ? "Market hours" : "Market closed";
    throw e;
  }
}
function resultHTML(r, cs, capital) {
  const D = window.TA_DATA;
  return `<div class="card" style="margin-top:16px"><span class="pill green">REAL DATA</span>
  <p class="sub" style="font-size:14px">Source: ${TA.source} · ${cs.length.toLocaleString("en-IN")} five-minute candles · ${TA.fmtDate(cs[0].t)} to ${TA.fmtDate(cs[cs.length-1].t)} · Last price ${TA.fmtINR(cs[cs.length-1].c,2)} · Per 1 unit of index${capital ? `, test money ${TA.fmtINR(capital)} for scale` : ""}.</p>
  <div class="big ${r.net >= 0 ? "pos" : "neg"}" style="margin-top:10px">${TA.signed(r.net)} after charges</div>
  <p class="sub" style="font-size:15px"><b>${r.trades.length} trades</b> · ${r.won} won · ${r.trades.length - r.won} lost · Before charges ${TA.signed(r.gross)} · Charges ${TA.fmtINR(r.charges)} (approx ₹${D.chargePerTrade}/trade) · Worst fall −${TA.fmtINR(Math.abs(r.worst))}</p>
  <p class="sub" style="font-size:15px">${r.net > 0 ? "This idea made money in this period after charges — still not proof it will repeat. Paper trade it before any real money." : "This idea lost money after charges in this period. Do not use real money on it."}</p>
  <div class="tablewrap"><table><tr><th>Bought at</th><th>Buy price</th><th>Sell price</th><th>Before charges (₹)</th><th>Charges (₹)</th><th>Final profit/loss (₹)</th><th>Why it closed</th></tr>
  ${r.trades.map(t => `<tr><td>${TA.fmtTime(t.in)}</td><td>${t.buy.toFixed(2)}</td><td>${t.sell.toFixed(2)}</td><td>${t.gross.toFixed(2)}</td><td>${t.charges.toFixed(2)}</td><td class="${t.net >= 0 ? "pos" : "neg"}">${t.net.toFixed(2)}</td><td>${t.why}</td></tr>`).join("")}
  </table></div></div>`;
}

const escapeHTML = value => String(value ?? "").replace(/[&<>"']/g, ch =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
const dataFail = `<div class="note">Real market data could not load, so no test was run. This site never shows fake results. Please try again in a few minutes.</div>`;
const IDEAS = { trend: "Going up — go with it", pullback: "Buy the dip", breakout: "Breakout", fade: "Calm market fade", kalman: "Kalman slope flip (research)" };

async function runAll(outId, risks) {
  const out = $(outId); out.innerHTML = `<p class="sub" style="margin-top:14px">Loading real data…</p>`;
  try {
    const cs = await TA.loadData(), rows = [];
    for (const idea of Object.keys(IDEAS)) for (const risk of risks) {
      const r = TA.backtest(cs, idea, risk);
      rows.push({ idea: IDEAS[idea], risk, ...r });
    }
    rows.sort((a, b) => b.net - a.net);
    out.innerHTML = `<div class="card" style="margin-top:16px"><span class="pill green">REAL DATA</span>
     <p class="sub">${TA.source} · ${cs.length.toLocaleString("en-IN")} candles · ${TA.fmtDate(cs[0].t)} to ${TA.fmtDate(cs[cs.length-1].t)} · per 1 unit, charges approx ₹${window.TA_DATA.chargePerTrade}/trade.</p>
     <div class="tablewrap"><table><tr><th>Idea</th><th>Risk</th><th>Trades</th><th>Won</th><th>Before charges</th><th>Charges</th><th>Final</th><th>Worst fall</th></tr>
     ${rows.map(r => `<tr><td>${r.idea}</td><td>${r.risk}</td><td>${r.trades.length}</td><td>${r.won}</td><td>${TA.signed(r.gross)}</td><td>${TA.fmtINR(r.charges)}</td><td class="${r.net >= 0 ? "pos" : "neg"}"><b>${TA.signed(r.net)}</b></td><td>−${TA.fmtINR(Math.abs(r.worst))}</td></tr>`).join("")}
     </table></div>
     <p class="sub">Fewer than 100 trades is not proof. A green row here still needs paper trading before any real money.</p></div>`;
  } catch (e) { out.innerHTML = dataFail; }
}

const BIND = {
  desk() {
    priceInto("niftyPrice", "niftyMeta", "mktStatus").then(cs => {
      TA.drawChart($("deskChart"), cs);
      $("chartMeta").textContent = TA.source + " · last candle " + TA.fmtTime(cs[cs.length-1].t) + " IST";
    }).catch(() => { $("chartMeta").textContent = "Chart data could not load. No fake chart is shown."; });
  },
  markets() {
    const go = () => priceInto("lmPrice", "lmMeta", "lmStatus").then(cs => {
      const day = cs.filter(c => new Date(c.t*1000).toLocaleDateString("en-CA",{timeZone:"Asia/Kolkata"}) ===
        new Date(cs[cs.length-1].t*1000).toLocaleDateString("en-CA",{timeZone:"Asia/Kolkata"}));
      $("lmHL").textContent = TA.fmtINR(Math.max(...day.map(c=>c.h)),2) + " / " + TA.fmtINR(Math.min(...day.map(c=>c.l)),2);
      TA.drawChart($("lmChart"), cs);
      $("lmChartMeta").textContent = TA.source + " · last candle " + TA.fmtTime(cs[cs.length-1].t) + " IST";
    }).catch(() => { $("lmChartMeta").textContent = "Chart data could not load. No fake chart is shown."; });
    go();
    $("lmRefresh").onclick = async () => { $("lmMeta").textContent = "Refreshing…"; try { await TA.loadData(true); } catch(e){} go(); };
  },
  position() {
    $("psBtn").onclick = () => {
      const cap = +$("psCap").value, risk = +$("psRisk").value, e = +$("psEntry").value, s = +$("psStop").value;
      const dist = Math.abs(e - s), maxLoss = cap * risk / 100;
      if (!dist || !cap) { $("psOut").innerHTML = `<div class="note">Entry and stop-loss must be different prices.</div>`; return; }
      const qty = Math.floor(maxLoss / dist);
      $("psOut").innerHTML = `<div class="grid">
        <div class="card"><h3>Max loss allowed</h3><div class="big">${TA.fmtINR(maxLoss)}</div><div class="sub">${risk}% of ${TA.fmtINR(cap)}</div></div>
        <div class="card"><h3>Quantity</h3><div class="big">${qty.toLocaleString("en-IN")} units</div><div class="sub">Stop distance ${TA.fmtINR(dist,2)} per unit</div></div>
        <div class="card"><h3>Money needed</h3><div class="big">${TA.fmtINR(qty * e)}</div><div class="sub">${qty === 0 ? "Even 1 unit risks more than your limit — skip this trade or move the stop closer." : "At entry price, before charges."}</div></div></div>`;
    };
  },
  journal() {
    const KEY = "ta_journal";
    const render = () => {
      const rows = JSON.parse(localStorage.getItem(KEY) || "[]");
      const total = rows.reduce((a, r) => a + (+r.pnl || 0), 0);
      $("jList").innerHTML = rows.length ? `<p class="sub" style="font-size:15px">Total: <b class="${total>=0?"pos":"neg"}">${TA.signed(total)}</b> · ${rows.length} entries (saved in this browser only)</p>
        <div class="tablewrap"><table><tr><th>Date</th><th>Instrument</th><th>P/L (₹)</th><th>Lesson</th></tr>
        ${rows.map(r => `<tr><td>${escapeHTML(r.date)}</td><td>${escapeHTML(r.inst)}</td><td class="${r.pnl>=0?"pos":"neg"}">${TA.signed(+r.pnl)}</td><td style="white-space:normal">${escapeHTML(r.note)}</td></tr>`).join("")}</table></div>`
        : `<p class="sub">No entries yet.</p>`;
    };
    render();
    $("jAdd").onclick = () => {
      const rows = JSON.parse(localStorage.getItem(KEY) || "[]");
      rows.unshift({ date: $("jDate").value || new Date().toISOString().slice(0,10), inst: $("jInst").value || "—", pnl: +$("jPnl").value || 0, note: $("jNote").value || "" });
      localStorage.setItem(KEY, JSON.stringify(rows)); render();
    };
  },
  practice() {
    let price = null, pos = null, bal = 10000;
    priceInto("prPrice", "prMeta").then(cs => { price = cs[cs.length-1].c; }).catch(() => {});
    $("prBuy").onclick = () => {
      if (!price) { $("prOut").innerHTML = dataFail; return; }
      if (pos) { $("prOut").innerHTML = `<div class="note">Close the open position first.</div>`; return; }
      pos = price; $("prPos").textContent = "Bought 1 unit at " + TA.fmtINR(price,2) + " (paper).";
    };
    $("prSell").onclick = () => {
      if (!pos || !price) { $("prOut").innerHTML = `<div class="note">No open paper position.</div>`; return; }
      const net = (price - pos) - window.TA_DATA.chargePerTrade; bal += net;
      $("prBal").textContent = TA.fmtINR(bal);
      $("prPos").textContent = "No open position.";
      $("prOut").innerHTML = `<div class="note">Closed at ${TA.fmtINR(price,2)}. Final ${TA.signed(net,2)} after approx ₹${window.TA_DATA.chargePerTrade} charges. Price is the real last price — it does not move while the market is closed.</div>`;
      pos = null;
    };
  },
  breakeven() {
    $("beBtn").onclick = () => {
      const spot = +$("beSpot").value, k = +$("beStrike").value, prem = +$("bePrem").value, lot = +$("beLot").value;
      $("beOut").innerHTML = `<div class="grid">
       <div class="card"><h3>Call breakeven</h3><div class="big">${(k+prem).toLocaleString("en-IN")}</div><div class="sub">NIFTY must close above this at expiry for a call buyer to profit, before charges.</div></div>
       <div class="card"><h3>Put breakeven</h3><div class="big">${(k-prem).toLocaleString("en-IN")}</div><div class="sub">NIFTY must close below this for a put buyer, before charges.</div></div>
       <div class="card"><h3>Premium for 1 lot</h3><div class="big">${TA.fmtINR(prem*lot)}</div><div class="sub">Max loss for a buyer (plus charges). Spot now: ${spot.toLocaleString("en-IN")}.</div></div></div>`;
    };
  },
  backtest() {
    const body = $("btBody");
    const show = t => {
      document.querySelectorAll("#btTabs button").forEach(b => b.classList.toggle("sel", b.dataset.t === t));
      if (t === "ready") body.innerHTML = `<div class="card" style="margin-top:16px"><h3>Ready-made ideas</h3>
        <p class="sub" style="font-size:15px">The 5 tested ideas live in the Strategy Builder with the same engine.</p>
        <p><a class="btn small" style="display:inline-block" href="#builder">Open Strategy Builder</a></p>
        <button class="btn small ghost" id="btAll">Or run all 5 here</button><div id="btOut"></div></div>`,
        $("btAll").onclick = () => runAll("btOut", ["normal"]);
      if (t === "photo") body.innerHTML = `<div class="note">Photo-to-strategy needs the owner's AI key, so it is off on the public site. No fake AI result is shown. Pick a ready-made idea instead — same honest engine.</div>`;
      if (t === "yaml") body.innerHTML = `<div class="card" style="margin-top:16px"><h3>Config strategies</h3>
        <p class="sub" style="font-size:15px">${window.TA_DATA.strategiesInRepo} strategies live in the TradeALGO GitHub repo as YAML configs. They run in the Python platform; this web version tests the 5 core ideas in your browser on real data.</p></div>`;
    };
    document.querySelectorAll("#btTabs button").forEach(b => b.onclick = () => show(b.dataset.t));
    show("ready");
  },
  reality() {
    $("rcBtn").onclick = () => {
      const t = +$("rcTrades").value || 1, ch = +$("rcCharge").value || 61, cap = +$("rcCap").value || 5000;
      const day = t * ch, month = day * 20;
      $("rcOut").innerHTML = `<div class="grid">
       <div class="card"><h3>Charges per day</h3><div class="big neg">${TA.fmtINR(day)}</div><div class="sub">${t} trades × ${TA.fmtINR(ch)}</div></div>
       <div class="card"><h3>Charges per month</h3><div class="big neg">${TA.fmtINR(month)}</div><div class="sub">20 trading days</div></div>
       <div class="card"><h3>Must earn daily just to break even</h3><div class="big">${TA.fmtINR(day)}</div><div class="sub">${(day/cap*100).toFixed(1)}% of capital every day, before any profit.</div></div></div>
       <div class="note">${day > cap * 0.02 ? "This frequency eats the capital in charges alone. It stays paper-only." : "Manageable frequency — still, profit must beat charges every single day."}</div>`;
    };
  },
  testlab() { $("tlBtn").onclick = () => runAll("tlOut", ["normal"]); },
  autotester() { $("atBtn").onclick = () => runAll("atOut", ["safe", "normal", "bold"]); },
  scanner() { $("scBtn").onclick = () => runAll("scOut", ["normal"]); },
  memebot() {},
  research() { indicators("rsGrid", true); },
  aiagent() {
    indicators("aiOut", false);
    const q = $("aiQuestion"), btn = $("aiAskBtn"), out = $("aiAnswer"), count = $("aiCount");
    const updateCount = () => { count.textContent = q.value.length + " / 800"; };
    q.addEventListener("input", updateCount); updateCount();
    btn.onclick = async () => {
      const question = q.value.trim();
      if (question.length < 3) {
        out.innerHTML = `<div class="note">Please write your question first.</div>`; q.focus(); return;
      }
      const D = window.TA_DATA, P = D.paper;
      const shape = ($("aiOut").textContent || "").replace(/\s+/g, " ").trim().slice(0, 500);
      const context = [
        "Paper record: " + P.daysRecorded + "/" + P.daysTotal + " days, net ₹" + P.net +
          " after charges, " + P.trades + " trades, " + P.winPct + "% won, last recorded " + P.lastRecorded + ".",
        "Rules: daily max loss ₹" + D.rules.dailyMaxLoss + ", daily profit lock ₹" + D.rules.dailyProfitLock +
          ", capital plan ₹" + D.capitalPlan + ", approx charges ₹" + D.chargePerTrade + "/trade.",
        "Candidates tested: " + D.candidatesTested + ", none passed all gates yet.",
        shape ? "Current rule-based market shape: " + shape : ""
      ].filter(Boolean).join("\n").slice(0, 1200);
      btn.disabled = true; btn.textContent = "AI is thinking…";
      out.innerHTML = `<p class="sub" style="margin-top:14px">Loading AI answer…</p>`;
      try {
        const r = await fetch("/api/ai", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ question, context })
        });
        const j = await r.json().catch(() => ({}));
        if (!r.ok) {
          const msg = r.status === 503
            ? "The AI key is not configured yet. The owner needs to add NVIDIA_API_KEY in Cloudflare — until then, the rule-based suggester above still works."
            : (j.error || "The AI answer did not arrive. Please try again in a few minutes.");
          out.innerHTML = `<div class="note">${escapeHTML(msg)}</div>`;
        } else {
          out.innerHTML = `<div class="card" style="margin-top:14px"><span class="pill green">NVIDIA AI</span>
            <p class="sub" style="font-size:15px;margin-top:10px">${escapeHTML(j.answer || "").replace(/\n/g, "<br>")}</p>
            <p class="sub">Paper only · Not financial advice · Test first, then paper trade.</p></div>`;
        }
      } catch (e) {
        out.innerHTML = `<div class="note">Could not connect to the AI. Check your internet and try again — no fake answer was shown.</div>`;
      }
      btn.disabled = false; btn.textContent = "Ask AI";
    };
  },
  builder() {
    let idea = "trend";
    document.querySelectorAll("#ideaChoices .choice").forEach(b => b.onclick = () => {
      document.querySelectorAll("#ideaChoices .choice").forEach(x => x.classList.remove("sel"));
      b.classList.add("sel"); idea = b.dataset.idea; $("result").innerHTML = "";
    });
    $("runBtn").onclick = async () => {
      const btn = $("runBtn"); btn.disabled = true; btn.textContent = "Loading real data…";
      try {
        const cs = await TA.loadData();
        $("result").innerHTML = resultHTML(TA.backtest(cs, idea, $("risk").value), cs, +$("capital").value || 10000);
      } catch (e) { $("result").innerHTML = dataFail; }
      btn.disabled = false; btn.textContent = "▶ RUN THE TEST";
    };
  },
  feedback() {
    $("fbBtn").onclick = () => {
      const rows = JSON.parse(localStorage.getItem("ta_feedback") || "[]");
      rows.unshift({ page: $("fbPage").value, kind: $("fbKind").value, msg: $("fbMsg").value, at: new Date().toISOString() });
      localStorage.setItem("ta_feedback", JSON.stringify(rows));
      $("fbOut").innerHTML = `<div class="note">Saved in this browser (${rows.length} total). Copy this to send it: <b>[${escapeHTML($("fbPage").value)}] ${escapeHTML($("fbKind").value)}: ${escapeHTML($("fbMsg").value)}</b></div>`;
    };
  },
  tick() {
    let base = null, n = 0, running = false;
    TA.loadData().then(cs => { base = cs[cs.length-1].c; $("tkPrice").textContent = TA.fmtINR(base,2);
      $("tkMeta").textContent = "Simulation starting point: real last price " + TA.fmtTime(cs[cs.length-1].t) + " IST. Ticks after this are simulated.";
    }).catch(() => { $("tkMeta").textContent = "Real starting price could not load, so simulation will not start. No fake price."; });
    $("tkBtn").onclick = () => {
      if (!base) return;
      running = !running; $("tkBtn").textContent = running ? "⏸ Stop simulation" : "▶ Start simulation";
      if (running) { let p = base; tickTimer = setInterval(() => { p += (Math.random() - 0.5) * 4; n++;
        $("tkPrice").textContent = TA.fmtINR(p,2); $("tkCount").textContent = n; }, 700); }
      else if (tickTimer) { clearInterval(tickTimer); tickTimer = null; }
    };
  },
  agentlab() {
    $("agBtn").onclick = async () => {
      $("agOut").innerHTML = `<p class="sub" style="margin-top:14px">Loading real data…</p>`;
      try {
        const cs = await TA.loadData();
        const profiles = [["Cautious agent", "trend", "safe"], ["Balanced agent", "pullback", "normal"], ["Aggressive agent", "breakout", "bold"]];
        $("agOut").innerHTML = `<div class="card" style="margin-top:16px"><span class="pill">SIMULATION ON REAL DATA</span>
         <div class="tablewrap"><table><tr><th>Agent</th><th>Idea</th><th>Trades</th><th>Won</th><th>Final after charges</th></tr>
         ${profiles.map(([name, idea, risk]) => { const r = TA.backtest(cs, idea, risk);
           return `<tr><td>${name}</td><td>${IDEAS[idea]}</td><td>${r.trades.length}</td><td>${r.won}</td><td class="${r.net>=0?"pos":"neg"}"><b>${TA.signed(r.net)}</b></td></tr>`; }).join("")}
         </table></div><p class="sub">${TA.source} · ${TA.fmtDate(cs[0].t)} to ${TA.fmtDate(cs[cs.length-1].t)}. Learning simulation, not proof.</p></div>`;
      } catch (e) { $("agOut").innerHTML = dataFail; }
    };
  },
  swarm() {
    $("swBtn").onclick = async () => {
      $("swOut").innerHTML = `<p class="sub" style="margin-top:14px">Loading real data…</p>`;
      try {
        const cs = await TA.loadData(), closes = cs.map(c => c.c), i = closes.length - 1;
        let bull = 0, bear = 0;
        [5,10,20,30,50].forEach(n => { TA.sma(closes, n, i) < closes[i] ? bull++ : bear++; });
        [7,14,21].forEach(n => { const r = TA.rsi(closes, n, i); r > 55 ? bull++ : r < 45 ? bear++ : 0; });
        const total = bull + bear;
        $("swOut").innerHTML = `<div class="grid">
         <div class="card"><h3>Bullish agents</h3><div class="big pos">${bull}</div><div class="sub">Price above their average / strong momentum</div></div>
         <div class="card"><h3>Bearish agents</h3><div class="big neg">${bear}</div><div class="sub">Price below their average / weak momentum</div></div>
         <div class="card"><h3>Swarm mood</h3><div class="big" style="font-size:22px">${bull > bear ? "Mostly bullish" : bear > bull ? "Mostly bearish" : "Mixed"}</div>
         <div class="sub">${total} indicator agents on real data, last candle ${TA.fmtTime(cs[i].t)} IST. Mood is not a prediction.</div></div></div>`;
      } catch (e) { $("swOut").innerHTML = dataFail; }
    };
  }
};

async function indicators(outId, grid) {
  try {
    const cs = await TA.loadData(), closes = cs.map(c => c.c), i = closes.length - 1;
    const s20 = TA.sma(closes, 20, i), s50 = TA.sma(closes, 50, i), r = TA.rsi(closes, 14, i);
    const day = cs.filter(c => new Date(c.t*1000).toLocaleDateString("en-CA",{timeZone:"Asia/Kolkata"}) ===
      new Date(cs[i].t*1000).toLocaleDateString("en-CA",{timeZone:"Asia/Kolkata"}));
    const range = Math.max(...day.map(c=>c.h)) - Math.min(...day.map(c=>c.l));
    const trend = s20 > s50 ? "Up (short average above long)" : "Down (short average below long)";
    const fit = s20 > s50 && r < 40 ? "Buy the dip" : s20 > s50 ? "Going up — go with it" : r < 30 ? "Calm market fade" : "No clear fit — waiting is also a position";
    const cards = `
     <div class="card"><h3>NIFTY last price</h3><div class="big">${TA.fmtINR(closes[i],2)}</div><div class="sub">${TA.fmtTime(cs[i].t)} IST · ${TA.source}</div></div>
     <div class="card"><h3>Trend</h3><div class="big" style="font-size:20px">${trend}</div><div class="sub">20-candle avg ${TA.fmtINR(s20,2)} · 50-candle avg ${TA.fmtINR(s50,2)}</div></div>
     <div class="card"><h3>Momentum (RSI 14)</h3><div class="big">${r.toFixed(0)}</div><div class="sub">${r > 70 ? "Hot — stretched up" : r < 30 ? "Cold — stretched down" : "Normal zone"}</div></div>
     <div class="card"><h3>Last session range</h3><div class="big">${range.toFixed(0)} pts</div><div class="sub">High minus low of the last session.</div></div>`;
    $(outId).innerHTML = grid ? cards :
      `<p class="sub" style="font-size:15px">Trend: <b>${trend}</b> · RSI <b>${r.toFixed(0)}</b> · Last price <b>${TA.fmtINR(closes[i],2)}</b> (${TA.fmtTime(cs[i].t)} IST, ${TA.source}).</p>
       <p class="sub" style="font-size:16px">Suggested idea to test: <b>${fit}</b></p>
       <p><a class="btn small" style="display:inline-block" href="#builder">Test it in Strategy Builder</a></p>`;
  } catch (e) {
    $(outId).innerHTML = `<div class="card"><h3>Real data could not load</h3><div class="sub">No fake readings are shown. Try again in a few minutes.</div></div>`;
  }
}
/* Sidebar toggle — purani website jaisa: khula ho toh button sidebar ke
   andar top-right, band ho toh bahar top-left. Phone par drawer khulta hai. */
$("sideToggle").onclick = () => {
  const btn = $("sideToggle");
  if (window.innerWidth <= 900) {
    const open = document.body.classList.toggle("side-open");
    btn.textContent = open ? "‹" : "›";
    btn.setAttribute("aria-label", open ? "Close sidebar" : "Open sidebar");
  } else {
    const closed = document.body.classList.toggle("side-closed");
    btn.textContent = closed ? "›" : "‹";
    btn.setAttribute("aria-label", closed ? "Open sidebar" : "Close sidebar");
  }
};
if (window.innerWidth <= 900) $("sideToggle").textContent = "›";
route();
