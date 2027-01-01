/* TradeALGO app — router + page buttons. Naya page jodna ho:
   1) index.html sidebar me link, 2) pages.js me page, 3) yahan bind (agar button hai). */
const $ = id => document.getElementById(id);
const NAV = ["pricing","guide","how","build","desk","position","journal","practice","breakeven","backtest","reality","testlab","research","builder","aiagent","paper","markets","profile","feedback","live"];
const INFO_PAGES = ["pricing","guide","how","build","profile","live"];
let _chartResizeTO;
window.addEventListener("resize", () => {
  clearTimeout(_chartResizeTO);
  _chartResizeTO = setTimeout(() => {
    if (window.TA && window.TA.redrawVisibleCharts) window.TA.redrawVisibleCharts();
  }, 150);
});
const DO_THIS = {
 pricing:"Product page — what is free, what Pro (₹199/month, planned) adds, and the waitlist. No payment is taken today.",
 guide:"Info page — read this to know what each page does and in what order to use them.",
 desk:"Start here: <b>1)</b> Test an idea in Strategy Builder <b>2)</b> See the Paper Trading record <b>3)</b> Ask the AI Agent a question. The price and chart below are for viewing only.",
 how:"Info page — just read. There is nothing to run here.",
 build:"Info page — read this, then open Strategy Builder.",
 position:"Enter the numbers, then press <b>Calculate</b>.",
 journal:"Enter the trade details, then press <b>Add to journal</b>.",
 practice:"Press <b>Buy</b> to open a paper position, press <b>Sell</b> to close it.",
 breakeven:"Enter the numbers, then press <b>Calculate breakeven</b>.",
 backtest:"Pick a tab, then press <b>run all 4</b> — the result is shown after charges.",
 reality:"Enter trades per day, then press the button — see the true cost of charges.",
 testlab:"Press the button — every idea is tested on real data.",
 research:"Nothing to do — the market condition loads by itself. Just read.",
 builder:"<b>Step 1</b> pick an idea, <b>Step 2</b> money and risk, <b>Step 3</b> press <b>RUN THE TEST</b>.",
 aiagent:"Write your question, then press <b>Ask AI</b>. Answers may be in Hinglish if you ask in Hinglish.",
 paper:"Read the 90-day paper record, then use the pre-trade rule check before any paper trade.",
 markets:"Nothing to do — the price and chart load by themselves. Press Refresh for the latest data.",
 profile:"Info page — read your paper record and plan.",
 feedback:"Pick a page, write your message, then press the button.",
 live:"Locked — live trading is off. Paper trading only."
};
document.querySelectorAll("#nav a").forEach(a=>{
  const info = INFO_PAGES.includes(a.dataset.p);
  a.insertAdjacentHTML("beforeend", `<span class="nav-badge ${info?"info":"work"}">${info?"INFO":"WORKING"}</span>`);
});



/* Pre-trade compliance check: Nvidia coach, oracle nahi.
   Sirf stated rules vs stated facts — prediction bilkul nahi. */
function bindCompliance(pre) {
  const btn = $(pre + "CompBtn"); if (!btn) return;
  btn.onclick = async () => {
    const out = $(pre + "CompOut");
    const trade = $(pre + "CompTrade").value.trim();
    if (!trade) { out.innerHTML = `<div class="note">Pehle proposed paper trade likho, phir rule check karo.</div>`; return; }
    btn.disabled = true; out.innerHTML = `<div class="note">Rules check ho rahe hain…</div>`;
    try {
      const r = await fetch("/api/ai", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode: "compliance",
          rules: { dailyMaxLoss: window.TA_DATA.rules.dailyMaxLoss,
                   dailyProfitLock: window.TA_DATA.rules.dailyProfitLock,
                   maxTradesPerDay: 1, noExpiryDay: true, neverAverageDown: true },
          account: { pnlToday: +$(pre + "CompPnl").value || 0,
                     tradesToday: +$(pre + "CompTrades").value || 0,
                     isExpiryDay: $(pre + "CompExpiry").checked },
          trade: { description: trade,
                   maxLoss: +$(pre + "CompMaxLoss").value || 0,
                   averagingDown: $(pre + "CompAvg").checked } }) });
      const j = await r.json().catch(() => ({}));
      if (!r.ok || !j.compliance) throw new Error(j.error || "AI unavailable");
      const c = j.compliance;
      const hard = Array.isArray(c.hardViolations) ? c.hardViolations : (c.violations || []);
      const aiFlagged = Array.isArray(c.aiViolations) ? c.aiViolations : [];
      out.innerHTML = `<div class="note">${c.allowed
        ? "✅ <b>Within your stated rules.</b> Paper only — ye profit ki guarantee nahi hai."
        : "⛔ <b>Rule violation — ye paper trade mat lo.</b>"}
        ${hard.length ? "<br><b>⛔ Blocked by rule</b> (deterministic):<br>" + hard.map(v => "• " + escapeHTML(v)).join("<br>") : ""}
        ${aiFlagged.length ? "<br><b>⚠️ AI flagged</b> (advisory, may be wrong):<br>" + aiFlagged.map(v => "• " + escapeHTML(v)).join("<br>") : ""}
        <br>${escapeHTML(c.reason || "")}
        <br><span class="sub">${escapeHTML(j.label || "Rule check only — no prediction, paper only")}</span></div>`;
    } catch (e) {
      out.innerHTML = `<div class="note">Rule check abhi nahi ho paya (${escapeHTML(e.message || "error")}). Apne rules khud dobara padho — bina check ke trade mat lo.</div>`;
    } finally { btn.disabled = false; }
  };
}

function route() {
  if (window.TA && TA.stopLivePolling) TA.stopLivePolling();
  if (window._ageTimer) { clearInterval(window._ageTimer); window._ageTimer = null; }
  let h = (location.hash || "#desk").slice(1);
  if (!NAV.includes(h)) h = "desk";
  $("page").innerHTML = `<div class="do-this"><span class="nav-badge ${INFO_PAGES.includes(h)?"info":"work"}">${INFO_PAGES.includes(h)?"INFO PAGE":"WORKING TOOL"}</span><span>${DO_THIS[h]||""}</span></div>`
    + `<div class="page-video"><div class="pv-head">▶ Watch: how this page works <span>(16 sec, English voice)</span></div><video id="pageVideo" controls preload="none" playsinline></video></div>`
    + window.TA_PAGES[h]();
  loadPageVideo(h);
  document.querySelectorAll("#nav a").forEach(a => a.classList.toggle("active", a.dataset.p === h));
  document.body.classList.remove("side-open");
  if (window.innerWidth <= 900) $("sideToggle").textContent = "›";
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
    const pEl = $(priceId);
    const oldVal = pEl.dataset.lastVal, newVal = last.c.toFixed(2);
    pEl.textContent = TA.fmtINR(last.c, 2);
    if (oldVal && oldVal !== newVal) {
      pEl.classList.add("live-flash");
      setTimeout(() => pEl.classList.remove("live-flash"), 800);
    }
    pEl.dataset.lastVal = newVal;
    $(metaId).textContent = (open ? "Delayed · " : "Last session / delayed · ") + TA.fmtTime(last.t) + " IST · " + TA.source;
    if (statusId) $(statusId).innerHTML = `<span class="mkt-dot ${open ? "open" : "closed"}"></span>` + (open ? "Market hours (delayed)" : "Market closed");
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
  <p class="sub" style="font-size:15px">${r.fillModel ? r.fillModel.label : ""} ${r.signals != null ? `${r.signals} signals, ${r.filledSignals} filled, ${r.unfilledSignals} unfilled (not counted).` : ""}</p>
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
     <p class="sub">${TA.source} · ${cs.length.toLocaleString("en-IN")} candles · ${TA.fmtDate(cs[0].t)} to ${TA.fmtDate(cs[cs.length-1].t)} · per 1 unit, charges approx ₹${window.TA_DATA.chargePerTrade}/trade. Paper only · limit order with price protection, unfilled signals are not counted.</p>
     <div class="tablewrap"><table><tr><th>Idea</th><th>Risk</th><th>Trades</th><th>Unfilled signals</th><th>Won</th><th>Before charges</th><th>Charges</th><th>Final</th><th>Worst fall</th></tr>
     ${rows.map(r => `<tr><td>${r.idea}</td><td>${r.risk}</td><td>${r.trades.length}</td><td>${r.unfilledSignals ?? 0}</td><td>${r.won}</td><td>${TA.signed(r.gross)}</td><td>${TA.fmtINR(r.charges)}</td><td class="${r.net >= 0 ? "pos" : "neg"}"><b>${TA.signed(r.net)}</b></td><td>−${TA.fmtINR(Math.abs(r.worst))}</td></tr>`).join("")}
     </table></div>
     <p class="sub">Fewer than 100 trades is not proof. A green row here still needs paper trading before any real money.</p></div>`;
  } catch (e) { out.innerHTML = dataFail; }
}

/* "updated Xs ago" timer + auto-refresh wiring for desk/markets only.
   Data stays labelled Delayed everywhere — this only re-fetches it. */
function startAgeTimer(ageId) {
  const ageEl = $(ageId);
  if (!ageEl || !document.body.contains(ageEl)) return; // stale caller from a page already left — don't clobber the live timer
  if (window._ageTimer) { clearInterval(window._ageTimer); window._ageTimer = null; }
  const paint = () => {
    if (!ageEl || !document.body.contains(ageEl)) return;
    ageEl.textContent = TA.marketOpen()
      ? "Delayed · auto-refresh every 60s · updated " + TA.fmtAge(TA.lastFetchAge())
      : "Market closed · auto-refresh every 5 min · updated " + TA.fmtAge(TA.lastFetchAge());
  };
  paint();
  window._ageTimer = setInterval(paint, 1000);
}
function pollInto(priceId, metaId, statusId, chartId, chartMetaId) {
  if (!$(priceId)) return; // stale caller — don't start (or clobber) a poll for a page that's gone
  TA.startLivePolling(cs => {
    if (!$(priceId)) return; // navigated away mid-poll
    const last = cs[cs.length - 1], open = TA.marketOpen();
    const pEl = $(priceId), oldVal = pEl.dataset.lastVal, newVal = last.c.toFixed(2);
    pEl.textContent = TA.fmtINR(last.c, 2);
    if (oldVal && oldVal !== newVal) {
      pEl.classList.add("live-flash");
      setTimeout(() => pEl.classList.remove("live-flash"), 800);
    }
    pEl.dataset.lastVal = newVal;
    $(metaId).textContent = (open ? "Delayed · " : "Last session / delayed · ") + TA.fmtTime(last.t) + " IST · " + TA.source;
    if (statusId && $(statusId)) $(statusId).innerHTML = `<span class="mkt-dot ${open ? "open" : "closed"}"></span>` + (open ? "Market hours (delayed)" : "Market closed");
    const chart = $(chartId);
    if (chart) { TA.drawChart(chart, cs, { animate: false }); TA.pulseLatestCandle(chart); }
    if ($(chartMetaId)) $(chartMetaId).textContent = TA.source + " · last candle " + TA.fmtTime(last.t) + " IST";
  });
}

const BIND = {
  pricing() {
    const KEY = "ta_pro_waitlist";
    const show = () => { try { const r = JSON.parse(localStorage.getItem(KEY) || "null");
      if (r && r.email) $("wlOut").innerHTML = `<div class="note green">You are counted on this device (${escapeHTML(r.email)}). Nothing was sent — no email server yet.</div>`; } catch(e){} };
    show();
    const jump = $("wlJump"); if (jump) jump.onclick = () => { const w = $("proWaitlist"); if (w) w.scrollIntoView({ behavior: "smooth", block: "start" }); const e = $("wlEmail"); if (e) e.focus({ preventScroll: true }); };
    $("wlBtn").onclick = () => {
      const email = $("wlEmail").value.trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { $("wlOut").innerHTML = `<div class="note">Enter a valid email to be counted.</div>`; return; }
      try { localStorage.setItem(KEY, JSON.stringify({ email, at: new Date().toISOString() })); } catch(e){}
      show();
    };
  },
  desk() {
    priceInto("niftyPrice", "niftyMeta", "mktStatus").then(cs => {
      const chart = $("deskChart");
      TA.drawChart(chart, cs, { animate: true });
      TA.attachChartHover(chart);
      TA.pulseLatestCandle(chart);
      $("chartMeta").textContent = TA.source + " · last candle " + TA.fmtTime(cs[cs.length-1].t) + " IST";
      startAgeTimer("mktAge");
      pollInto("niftyPrice", "niftyMeta", "mktStatus", "deskChart", "chartMeta");
    }).catch(() => { $("chartMeta").textContent = "Chart data could not load. No fake chart is shown."; });
  },
  markets() {
    const go = () => priceInto("lmPrice", "lmMeta", "lmStatus").then(cs => {
      const day = cs.filter(c => new Date(c.t*1000).toLocaleDateString("en-CA",{timeZone:"Asia/Kolkata"}) ===
        new Date(cs[cs.length-1].t*1000).toLocaleDateString("en-CA",{timeZone:"Asia/Kolkata"}));
      $("lmHL").textContent = TA.fmtINR(Math.max(...day.map(c=>c.h)),2) + " / " + TA.fmtINR(Math.min(...day.map(c=>c.l)),2);
      const chart = $("lmChart");
      TA.drawChart(chart, cs, { animate: true });
      TA.attachChartHover(chart);
      TA.pulseLatestCandle(chart);
      $("lmChartMeta").textContent = TA.source + " · last candle " + TA.fmtTime(cs[cs.length-1].t) + " IST";
      startAgeTimer("lmAge");
      pollInto("lmPrice", "lmMeta", "lmStatus", "lmChart", "lmChartMeta");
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
    bindCompliance("j");
  },
  paper() { bindCompliance("p"); },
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
    const fitCard = () => {
      const cap = +$("csCap").value || 10000, buf = (+$("csBuf").value || 70) / 100;
      const rows = TA.capitalFitExample(cap, buf, $("csExpiry").value || "");
      $("csFit").innerHTML = `<div class="card" style="margin:12px 0"><h3>Capital fit at ${TA.fmtINR(cap)} (${Math.round(buf*100)}% use = ${TA.fmtINR(cap*buf)})</h3>` +
        rows.map(x => `<div class="sub" style="font-size:15px">${x.instrument}: 2-step default width (${2*x.step} pts) spread, lot ${x.lot} — gross max loss before credit ${TA.fmtINR(x.grossMaxLoss)} → ${x.fits ? "fits" : "does not fit"} the limit. Credit received lowers the real max loss.</div>`).join("") + `</div>`;
    };
    fitCard();
    ["csCap","csBuf","csExpiry"].forEach(id => $(id).addEventListener("input", fitCard));
    // Spot source tracking: auto-filled spot is cleared on instrument
    // switch; a manually typed spot is preserved.
    let spotState = { value: "", source: "manual", instrument: null };
    $("csSpot").addEventListener("input", () => {
      spotState = { value: $("csSpot").value, source: "manual", instrument: null };
    });
    $("csInst").addEventListener("change", () => {
      const next = TA.spotAfterInstrumentChange(spotState, $("csInst").value);
      spotState = next;
      if (next.cleared) {
        $("csSpot").value = "";
        $("csSpotMeta").textContent = "Instrument changed — auto-filled spot cleared. Tap \u201cUse spot\u201d to load the " + $("csInst").value + " delayed spot, or type it yourself.";
      }
    });
    $("csSpotBtn").onclick = async () => {
      const inst = $("csInst").value, dir = $("csDir").value;
      let spot = +$("csSpot").value, meta = "Manual spot typed by you — not live.";
      if (!(spot > 0) || spotState.source === "auto") {
        $("csSpotMeta").textContent = "Loading delayed spot…";
        try {
          const s = await TA.loadSpot(inst);
          spot = s.spot; $("csSpot").value = Math.round(spot);
          spotState = { value: $("csSpot").value, source: "auto", instrument: inst };
          meta = inst + " spot " + TA.fmtINR(spot) + " as of " + TA.fmtTime(s.at) + " IST · " + s.label + ".";
        } catch (e) {
          $("csSpotMeta").textContent = "Delayed spot could not load — type the spot yourself above, then tap again. No fake price is shown.";
          return;
        }
      }
      const sug = TA.suggestStrikes(spot, inst, dir);
      $("csShortK").value = sug.shortStrike; $("csLongK").value = sug.longStrike;
      $("csSpotMeta").textContent = meta + " ATM " + sug.atm.toLocaleString("en-IN") + " → short " + sug.shortStrike.toLocaleString("en-IN") + ", long " + sug.longStrike.toLocaleString("en-IN") + " (2 steps OTM, width " + (2*sug.step) + " pts). Premiums are still manual — not live prices.";
    };
    $("obBtn").onclick = async () => {
      $("obOut").innerHTML = `<p class="sub" style="margin-top:14px">Loading real NIFTY candles…</p>`;
      try {
        const cs = await TA.loadData();
        const r = TA.optionsSpreadBacktest(cs, { instrument:"NIFTY", direction:$("obDir").value,
          ivPct:+$("obIv").value||13, otmSteps:+$("obOtm").value||2, widthSteps:+$("obWidth").value||2,
          capital:+$("csCap").value||10000 });
        $("obOut").innerHTML = `<div class="card" style="margin-top:16px"><span class="pill">SYNTHETIC / MODELLED</span>
         <p class="sub" style="font-size:14px">${r.label}. Spot source: ${TA.source}.</p>
         <div class="big ${r.net>=0?"pos":"neg"}">${TA.signed(r.net)} modelled, after costs</div>
         <p class="sub" style="font-size:15px">${r.trades.length} spreads · ${r.won} won · charges ${TA.fmtINR(r.charges)} · worst fall −${TA.fmtINR(Math.abs(r.worst))}<br>
         In-sample: ${r.inSample.trades} trades ${TA.signed(r.inSample.net)} · <b>Out-of-sample: ${r.oos.trades} trades ${TA.signed(r.oos.net)}</b></p>
         <p class="sub">Modelled result only — real option premiums, IV changes and fills will differ. Paper trade before any real money. No profit guarantee.</p></div>`;
      } catch(e){ $("obOut").innerHTML = dataFail; }
    };
    $("csBtn").onclick = () => {
      const r = TA.creditSpread({
        instrument: $("csInst").value, direction: $("csDir").value,
        capital: +$("csCap").value, buffer: (+$("csBuf").value || 70) / 100,
        shortStrike: +$("csShortK").value, longStrike: +$("csLongK").value,
        shortPremium: +$("csShortP").value, longPremium: +$("csLongP").value,
        expiryISO: $("csExpiry").value || "",
        broker: $("csBroker").value, brokerPerOrder: $("csBrokerCustom").value,
        planning: $("csPlanning").checked
      });
      const c = r.costs, row = (k, v) => `<tr><td>${k}</td><td>${TA.fmtINR(v, 2)}</td></tr>`;
      $("csOut").innerHTML = `<div class="grid">
       <div class="card"><h3>Max profit (before costs)</h3><div class="big pos">${TA.fmtINR(r.maxProfit)}</div><div class="sub">${r.credit} pts credit × lot ${r.lot}</div></div>
       <div class="card"><h3>Max loss</h3><div class="big neg">${TA.fmtINR(r.maxLoss)}</div><div class="sub">Defined risk, width ${r.width} pts</div></div>
       <div class="card"><h3>Breakeven</h3><div class="big">${r.breakeven.toLocaleString("en-IN")}</div><div class="sub">Weekly expiry: ${r.expiryName}</div></div>
       <div class="card"><h3>Est. costs / max profit</h3><div class="big">${Math.round(r.costPct * 100)}%</div><div class="sub">${TA.fmtINR(c.total, 2)} round trip (estimate)</div></div></div>
       <div class="card" style="margin-top:16px"><h3>Estimated cost breakdown</h3><div class="tablewrap"><table>
       ${row("Brokerage", c.brokerage)}${row("STT", c.stt)}${row("Exchange", c.exchange)}${row("SEBI", c.sebi)}${row("Stamp duty", c.stamp)}${row("GST", c.gst)}${row("Slippage", c.slippage)}${row("Total", c.total)}
       </table></div></div>
       <div class="note">${r.deployable ? "✅ Passes all paper guards" + ($("csPlanning").checked ? " in planning mode (session checks ignored)" : " right now") + ". Paper only — this is not a trade recommendation. Broker preset: " + r.brokerName + " ₹" + r.perOrder + "/order (estimate)." : "⛔ Not deployable: " + r.reasons.join(" · ")}${r.notes && r.notes.length ? " · " + r.notes.join(" · ") : ""}</div>`;
    };
    // Rationale check: guard first, then ask AI if the stated reason matches data.
    const rat = $("csRationale"), ratCount = $("csRationaleCount");
    if (rat && ratCount) {
      const updateRatCount = () => { ratCount.textContent = rat.value.length + " / 400"; };
      rat.addEventListener("input", updateRatCount); updateRatCount();
    }
    if ($("csReasonBtn")) $("csReasonBtn").onclick = async () => {
      const btn = $("csReasonBtn");
      const out = $("csReasonOut");
      const rationale = (($("csRationale") || {}).value || "").trim();
      if (rationale.length < 10) {
        out.innerHTML = `<div class="note">Write a bit more — at least 10 characters. Real reasons are specific.</div>`;
        return;
      }
      const instrument = $("csInst").value;
      const r = TA.creditSpread({
        instrument, direction: $("csDir").value,
        capital: +$("csCap").value, buffer: (+$("csBuf").value || 70) / 100,
        shortStrike: +$("csShortK").value, longStrike: +$("csLongK").value,
        shortPremium: +$("csShortP").value, longPremium: +$("csLongP").value,
        expiryISO: $("csExpiry").value || "",
        broker: $("csBroker").value, brokerPerOrder: $("csBrokerCustom").value,
        planning: $("csPlanning").checked
      });
      if (!r.deployable) {
        out.innerHTML = `<div class="note">⛔ Deterministic rules failed — fix these first: ${escapeHTML(r.reasons.join(" · "))}. The AI review will not run until rules pass.</div>`;
        return;
      }
      if (instrument !== "NIFTY") {
        out.innerHTML = `<div class="note">✅ Rules passed. AI rationale check is NIFTY-only for now — SENSEX has no candle data here. Consider reviewing your reason manually, or re-run with NIFTY selected.</div>`;
        return;
      }
      btn.disabled = true;
      const summary = await TA.marketSummary("NIFTY");
      if (!summary) {
        btn.disabled = false;
        out.innerHTML = `<div class="note">✅ Rules passed, but the NIFTY indicator snapshot could not load — AI review skipped. Try again in a few minutes.</div>`;
        return;
      }
      const context = [
        "Trade: " + instrument + " " + $("csDir").value,
        "Short " + $("csShortK").value + " / Long " + $("csLongK").value +
          ", width " + r.width + " pts, credit " + r.credit + " pts",
        "Max loss ₹" + Math.round(r.maxLoss) + " (lot " + r.lot + "), capital ₹" + (+$("csCap").value || 0),
        "Expiry " + ($("csExpiry").value || ("next " + r.expiryName)) +
          " · broker " + r.brokerName + " ₹" + r.perOrder + "/order",
        "NIFTY indicators: " + summary
      ].join("\n");
      out.innerHTML = `<p class="sub" style="margin-top:14px">Rules passed. Asking Nvidia AI to compare your rationale with the actual NIFTY indicators…</p>`;
      try {
        const resp = await fetch("/api/ai", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ mode: "rationale", question: rationale, context })
        });
        const j = await resp.json().catch(() => ({}));
        if (!resp.ok) {
          out.innerHTML = `<div class="note">✅ Rules passed. AI review unavailable right now: ${escapeHTML(j.error || "unknown")}. No fake review shown.</div>`;
          return;
        }
        const parsed = TA.parseRationaleCheck(j.rationale);
        if (!parsed) {
          out.innerHTML = `<div class="note">✅ Rules passed. The AI response could not be parsed — treating as "no review". No fake answer shown.</div>`;
          return;
        }
        const tone = parsed.verdict === "matches" ? "green" : parsed.verdict === "mismatch" ? "red" : "blue";
        const label = parsed.verdict === "matches" ? "MATCHES DATA" : parsed.verdict === "mismatch" ? "CONTRADICTS DATA" : "UNCLEAR RATIONALE";
        out.innerHTML = `<div class="note ${tone}"><b>Rules passed ✓</b> · AI review: <b>${label}</b><br>${escapeHTML(parsed.explanation)}<br><span style="font-size:13px;opacity:.8">AI-generated review · paper only · no profit guarantee</span></div>`;
      } catch (e) {
        out.innerHTML = `<div class="note">✅ Rules passed. Could not reach AI — no fake review shown.</div>`;
      } finally {
        btn.disabled = false;
      }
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
  research() { indicators("rsGrid", true); },
  aiagent() {
    indicators("aiOut", false);
    const q = $("aiQuestion"), btn = $("aiAskBtn"), out = $("aiAnswer"), count = $("aiCount");
    const updateCount = () => { count.textContent = q.value.length + " / 800"; };
    q.addEventListener("input", updateCount); updateCount();
    $("aiGenBtn").onclick = async () => {
      const gb=$("aiGenBtn"), gout=$("aiGenOut");
      gb.disabled=true; gb.textContent="Nvidia AI generating…";
      gout.innerHTML=`<p class="sub" style="margin-top:14px">Generating… (max ~22 sec)</p>`;
      try{
        const r=await fetch("/api/ai",{method:"POST",headers:{"Content-Type":"application/json"},
          body:JSON.stringify({mode:"strategy",capital:+$("aiGenCap").value||10000,instrument:$("aiGenInst").value,question:"generate strategy"})});
        const j=await r.json().catch(()=>({}));
        const st=TA.parseAiStrategy(j.strategy);
        if(!r.ok||!st){ gout.innerHTML=`<div class="note">${escapeHTML(j.error||"AI strategy nahi bani — dobara try karo. No fake strategy shown.")}</div>`; }
        else{
          const inst=$("aiGenInst").value, lot=TA.INSTRUMENTS[inst].lotFor(TA.nextExpiryISO(inst));
          const width=st.widthSteps*TA.INSTRUMENTS[inst].step, grossMaxLoss=width*lot;
          let bt="";
          try{ const cs=await TA.loadData();
            const b=TA.optionsSpreadBacktest(cs,{instrument:"NIFTY",direction:st.direction,otmSteps:st.otmSteps,widthSteps:st.widthSteps,ivPct:st.ivPct,holdBars:st.holdBars,stopPctOfMaxLoss:st.stopPctOfMaxLoss,targetPctOfCredit:st.targetPctOfCredit,capital:+$("aiGenCap").value||10000});
            bt=`<p class="sub" style="font-size:15px">${inst==="SENSEX"?"SENSEX strategy — NIFTY reference backtest only (SENSEX spot candles not loaded), modelled premiums":"Synthetic backtest (NIFTY spot, modelled premiums)"}: ${b.trades.length} spreads, ${TA.signed(b.net)} after costs · out-of-sample ${b.oos.trades} trades ${TA.signed(b.oos.net)}. Modelled only, not real premiums.</p>`;
          }catch(e){ bt=`<p class="sub">Backtest data load nahi hua — koi fake result nahi dikhaya.</p>`; }
          gout.innerHTML=`<div class="card" style="margin-top:14px"><span class="pill">AI-GENERATED · UNPROVEN</span>
           <h3 style="margin-top:10px">${escapeHTML(st.name)}</h3>
           <p class="sub" style="font-size:15px">${inst} ${st.direction==="bull_put"?"bull put":"bear call"} · short ${st.otmSteps} steps OTM · width ${width} pts · IV guess ${st.ivPct}% · hold ${st.holdBars} bars · stop ${st.stopPctOfMaxLoss}% of max loss · target ${st.targetPctOfCredit}% of credit<br>
           Gross max loss before credit ≈ ${TA.fmtINR(grossMaxLoss)} (lot ${lot}) vs capital ${TA.fmtINR(+$("aiGenCap").value||10000)} — ${grossMaxLoss<=(+$("aiGenCap").value||10000)*0.7?"capital fit: fits 70% limit (full guard check premiums ke saath calculator me karo)":"⛔ capital fit: exceeds 70% limit, paper me bhi size ghatao"}<br>${escapeHTML(st.rationale)}</p>${bt}
           <p class="sub">Paper only · No profit guarantee · Live orders OFF. Guard calculator me premiums daal ke dobara check karo.</p></div>`;
        }
      }catch(e){ gout.innerHTML=`<div class="note">AI connect nahi hua — dobara try karo, no fake strategy shown.</div>`; }
      gb.disabled=false; gb.textContent="Generate strategy with Nvidia AI";
    };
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
        const risk = $("risk").value;
        $("result").innerHTML = resultHTML(TA.backtest(cs, idea, risk), cs, +$("capital").value || 10000)
          + `<div style="margin-top:16px"><button class="btn ghost" id="validateBtn">🔬 Validate this strategy (statistical + AI review)</button></div><div id="validateOut"></div>`;
        // Wire validator. idea + risk are in closure from this handler.
        $("validateBtn").onclick = async () => {
          const vbtn = $("validateBtn"); const vout = $("validateOut");
          vbtn.disabled = true; vout.innerHTML = `<p class="sub" style="margin-top:12px">Running statistical checks…</p>`;
          let v;
          try { v = TA.validateStrategy(cs, { idea, risk }); }
          catch (e) {
            vbtn.disabled = false;
            vout.innerHTML = `<div class="note">Validation could not run: ${escapeHTML(String(e.message || e))}.</div>`;
            return;
          }
          // Render deterministic checks first — always shown.
          const checkCards = v.checks.map(c => {
            const border = c.level === "green" ? "rgba(32,217,160,.34)" : c.level === "yellow" ? "rgba(255,176,32,.34)" : "rgba(255,107,107,.34)";
            const pill = c.level === "green" ? "green" : c.level === "yellow" ? "" : "red";
            return `<div class="card" style="margin-top:8px;border-color:${border}"><div class="sub" style="font-size:15px"><b>${escapeHTML(c.id)}</b> · <span class="pill ${pill}">${c.pass ? "✓ PASS" : "✗ FAIL"}</span><br>${escapeHTML(c.note)}</div></div>`;
          }).join("");
          vout.innerHTML = `<div class="card" style="margin-top:16px"><h3>🔬 Statistical checks · ${escapeHTML(v.overallScore)} passed</h3>
            <p class="sub" style="font-size:14px">Deterministic checks — computed by the site, no AI. These alone can reject a strategy.</p>
            ${checkCards}
            <div id="aiReviewOut" style="margin-top:16px"><p class="sub">Asking AI for a coach review…</p></div></div>`;
          // AI review — coach, not oracle. Uses ONLY the check results, never predicts.
          const context = JSON.stringify({
            strategy: v.strategy,
            score: v.overallScore,
            net_after_charges: Math.round(v.full.net),
            trades: v.full.trades.length,
            win_rate_pct: v.full.trades.length ? Math.round(v.full.won / v.full.trades.length * 100) : 0,
            checks: v.checks.map(c => ({ id: c.id, pass: c.pass, level: c.level, note: c.note }))
          });
          try {
            const resp = await fetch("/api/ai", {
              method: "POST", headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ mode: "validate", question: "validate this strategy", context })
            });
            const j = await resp.json().catch(() => ({}));
            const out = $("aiReviewOut");
            if (!resp.ok) {
              out.innerHTML = `<div class="note">Statistical checks above are complete. AI review unavailable: ${escapeHTML(j.error || "unknown")}. No fake review shown.</div>`;
            } else {
              const parsed = TA.parseValidation(j.validation);
              if (!parsed) {
                out.innerHTML = `<div class="note">Statistical checks above are complete. AI review could not be parsed. No fake answer shown.</div>`;
              } else {
                const vLabel = parsed.verdict === "promising" ? "PROMISING" : parsed.verdict === "caution" ? "CAUTION" : "REJECT";
                const vClass = parsed.verdict === "promising" ? "green" : parsed.verdict === "caution" ? "" : "red";
                const steps = parsed.nextSteps.length
                  ? "<br><b>Next tests to try:</b>" + parsed.nextSteps.map(s => "<br>• " + escapeHTML(s)).join("")
                  : "";
                out.innerHTML = `<div class="note ${vClass === "green" ? "green" : vClass === "red" ? "red" : ""}"><b>AI coach verdict: ${vLabel}</b><br>${escapeHTML(parsed.explanation)}${steps}<br><span style="font-size:13px;opacity:.8">AI-generated review · paper only · no profit guarantee</span></div>`;
              }
            }
          } catch (e) {
            $("aiReviewOut").innerHTML = `<div class="note">Statistical checks above are complete. Could not reach AI — no fake review shown.</div>`;
          }
          vbtn.disabled = false; vbtn.textContent = "🔬 Re-run validation";
        };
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
};
if (window.innerWidth <= 900) $("sideToggle").textContent = "›";

// Sidebar toggle. Mobile (≤900px): side-open drawer on/off.
// Desktop (≥900px): side-closed column collapse on/off.
$("sideToggle").onclick = () => {
  const b = document.body, t = $("sideToggle");
  if (window.innerWidth <= 900) {
    b.classList.remove("side-closed");
    b.classList.toggle("side-open");
    t.textContent = b.classList.contains("side-open") ? "‹" : "›";
  } else {
    b.classList.remove("side-open");
    b.classList.toggle("side-closed");
    t.textContent = b.classList.contains("side-closed") ? "›" : "‹";
  }
};
route();
