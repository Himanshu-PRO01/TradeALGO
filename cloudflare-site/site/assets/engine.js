/* TradeALGO engine — real NIFTY data load + strategy test.
   Price feed fix (21 Dec 2026): zip-upload deploy par functions/ compile
   nahi hota tha, isliye /api/nifty live par tha hi nahi. Ab site ke saath
   _worker.js jata hai (zip deploy par bhi /api/nifty chalta hai), aur
   browser me saare real-data raste ek saath race karte hain — jo pehle
   sahi data de, wahi jeet-ta hai. Sab fail hon toh last good real data
   cache se dikhta hai, saaf label ke saath. Fake data kabhi nahi. */
window.TA = (() => {
  let candles = null, source = "";
  const YAHOO = h => "https://" + h + ".finance.yahoo.com/v8/finance/chart/%5ENSEI?range=1mo&interval=5m&includePrePost=false";
  const CACHE_KEY = "ta_nifty_candles_v2";

  const istMinsOf = t => { const d = new Date(t * 1000); return ((d.getUTCHours() + 5) % 24) * 60 + d.getUTCMinutes() + 30; };
  function cleanCandles(list) {
    if (!Array.isArray(list)) throw new Error("no candles");
    const now = Date.now() / 1000 + 600, seen = new Set(), out = [];
    for (const x of list) {
      const t = +x.t, o = +x.o, h = +x.h, l = +x.l, c = +x.c;
      if (![t, o, h, l, c].every(Number.isFinite) || c <= 0 || t > now || seen.has(t)) continue;
      const m = istMinsOf(t); if (m >= 930 || m < 555) continue; // sirf 09:15–15:25 IST bars
      seen.add(t); out.push({ t, o, h, l, c });
    }
    out.sort((a, b) => a.t - b.t);
    if (out.length < 50) throw new Error("too few candles");
    return out;
  }
  function parseYahoo(j) {
    const res = j && j.chart && j.chart.result && j.chart.result[0];
    if (!res) throw new Error("no data");
    const ts = res.timestamp || [], q = (res.indicators.quote || [])[0] || {}, raw = [];
    for (let i = 0; i < ts.length; i++)
      if (q.close && q.close[i] != null) raw.push({ t: ts[i], o: q.open[i], h: q.high[i], l: q.low[i], c: q.close[i] });
    return cleanCandles(raw);
  }
  async function tryFetch(url, parse, ms) {
    const ctrl = new AbortController(); const to = setTimeout(() => ctrl.abort(), ms || 14000);
    try {
      const r = await fetch(url, { signal: ctrl.signal, cache: "no-store" });
      if (!r.ok) throw new Error(r.status);
      return parse(await r.json());
    } finally { clearTimeout(to); }
  }
  function saveCache(cs) { try { localStorage.setItem(CACHE_KEY, JSON.stringify({ at: Date.now(), candles: cs })); } catch (e) {} }
  function readCache() {
    try {
      const j = JSON.parse(localStorage.getItem(CACHE_KEY) || "null");
      if (!j) return null;
      return { at: j.at, candles: cleanCandles(j.candles) };
    } catch (e) { return null; }
  }
  async function loadData(force) {
    if (candles && !force) return candles;
    const y1 = YAHOO("query1"), y2 = YAHOO("query2");
    const tries = [
      ["/api/nifty", j => { const cs = cleanCandles(j.candles); source = "Yahoo Finance delayed (site API)"; return cs; }],
      [y1, j => { const cs = parseYahoo(j); source = "Yahoo Finance delayed"; return cs; }],
      [y2, j => { const cs = parseYahoo(j); source = "Yahoo Finance delayed"; return cs; }],
      ["https://api.allorigins.win/raw?url=" + encodeURIComponent(y1), j => { const cs = parseYahoo(j); source = "Yahoo Finance delayed"; return cs; }],
      ["https://api.codetabs.com/v1/proxy?quest=" + encodeURIComponent(y2), j => { const cs = parseYahoo(j); source = "Yahoo Finance delayed"; return cs; }],
      ["https://corsproxy.io/?url=" + encodeURIComponent(y1), j => { const cs = parseYahoo(j); source = "Yahoo Finance delayed"; return cs; }]
    ];
    try {
      candles = await Promise.any(tries.map(([u, p]) => tryFetch(u, p)));
      _lastFetchAt = Date.now(); // set at load so the age timer never flashes "never"
      saveCache(candles);
      return candles;
    } catch (e) {
      const cached = readCache();
      if (cached) {
        candles = cached.candles;
        _lastFetchAt = cached.at || 0; // honest age: when the cached data was actually fetched
        source = "Cached real data (saved " + new Date(cached.at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) + " IST) — live feed not available right now";
        return candles;
      }
      throw new Error("data unavailable");
    }
  }
  const istNow = () => new Date(new Date().toLocaleString("en-US", { timeZone: "Asia/Kolkata" }));
  const marketOpen = () => { const d = istNow(), m = d.getHours() * 60 + d.getMinutes(); return d.getDay() >= 1 && d.getDay() <= 5 && m >= 555 && m <= 930; };
  /* Auto-refresh of the DELAYED feed: poll every 60s during market hours,
     every 5 min outside. Numbers update, labels stay "Delayed" — never LIVE. */
  let _pollTO = null, _pollGen = 0, _lastFetchAt = 0;
  function startLivePolling(onUpdate) {
    stopLivePolling();
    const gen = ++_pollGen;
    if (!_lastFetchAt && candles) _lastFetchAt = Date.now(); // initial load just happened
    async function tick() {
      if (gen !== _pollGen) return; // stale poll from old page — abort
      try {
        const cs = await loadData(true);
        if (gen !== _pollGen) return;
        // Cached fallback is not a fresh fetch — don't reset the age timer.
        if (!String(source).startsWith("Cached")) _lastFetchAt = Date.now();
        if (typeof onUpdate === "function") onUpdate(cs);
      } catch (e) { /* silent — keep last value, timer keeps ticking */ }
      if (gen !== _pollGen) return;
      const ms = marketOpen() ? 60000 : 300000; // 60s open, 5min closed
      _pollTO = setTimeout(tick, ms);
    }
    _pollTO = setTimeout(tick, marketOpen() ? 60000 : 300000);
  }
  function stopLivePolling() {
    _pollGen++;
    if (_pollTO) { clearTimeout(_pollTO); _pollTO = null; }
  }
  function lastFetchAge() {
    return _lastFetchAt ? Math.round((Date.now() - _lastFetchAt) / 1000) : null;
  }
  function fmtAge(seconds) {
    if (seconds == null) return "never";
    if (seconds < 5) return "just now";
    if (seconds < 60) return seconds + "s ago";
    if (seconds < 3600) return Math.floor(seconds / 60) + "m " + (seconds % 60) + "s ago";
    return Math.floor(seconds / 3600) + "h ago";
  }
  const fmtINR = (n, dec = 0) => "₹" + Math.abs(n).toLocaleString("en-IN", { minimumFractionDigits: dec, maximumFractionDigits: dec });
  const signed = (n, dec = 0) => (n >= 0 ? "+" : "−") + fmtINR(n, dec);
  const fmtTime = t => new Date(t * 1000).toLocaleString("en-IN", { timeZone: "Asia/Kolkata", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
  const fmtDate = t => new Date(t * 1000).toLocaleDateString("en-IN", { timeZone: "Asia/Kolkata", day: "numeric", month: "short", year: "numeric" });

  function sma(a, n, i) { if (i < n - 1) return null; let s = 0; for (let k = i - n + 1; k <= i; k++) s += a[k]; return s / n; }
  function rsi(c, n, i) { if (i < n) return null; let g = 0, l = 0; for (let k = i - n + 1; k <= i; k++) { const d = c[k] - c[k - 1]; if (d > 0) g += d; else l -= d; } return l === 0 ? 100 : 100 - 100 / (1 + g / l); }

  /* Bar-by-bar test, no look-ahead. Fill model (paper only): exchanges do
     not take plain market orders from algos, so every order here is a LIMIT
     order with price protection. Signal on bar i -> buy limit at
     signalClose * (1 + protectionBps), valid for fillWindowBars next bar(s).
     It fills only if a later bar trades at/below the limit (bar low <=
     limit); fill price is the bar open when marketable, else the limit,
     plus 2 bps slippage but NEVER worse than the limit. Unfilled signal =
     no trade, no charges, counted separately. Exits work the same way in
     reverse (sell limit at triggerClose * (1 - protectionBps)); an
     unfilled exit leaves the position open and the order is re-sent at the
     next bar's close. All-or-none: no partial fills are modelled.
     Defaults: protection 10 bps, validity 1 bar. Both configurable via opts. */
  const SLIPPAGE = 0.0002; // 2 bps per side
  const FILL_DEFAULTS = { protectionBps: 10, fillWindowBars: 1 };
  /* Pure fill check for one bar. side "buy": fills if bar.l <= limit.
     side "sell": fills if bar.h >= limit. Returns fill price (slippage
     applied, clamped so it is never worse than the limit) or null. */
  function limitFill(bar, limit, side) {
    if (!bar || !(limit > 0)) return null;
    if (side === "buy") {
      if (!(bar.l <= limit)) return null;
      const raw = Math.min(bar.o, limit);
      return Math.min(limit, raw * (1 + SLIPPAGE));
    }
    if (!(bar.h >= limit)) return null;
    const raw = Math.max(bar.o, limit);
    return Math.max(limit, raw * (1 - SLIPPAGE));
  }
  /* Causal local-linear-trend Kalman filter (level+slope), q=0.01, R=25.
     Uses only bars up to i — no look-ahead. Research version was 1h
     long/short; this website preset is long-only on 5m builder data. */
  function kalmanSlopes(closes) {
    let level = closes[0], slope = 0, p00 = 100, p01 = 0, p11 = 10;
    const q = 0.01, R = 25, out = [0];
    for (let i = 1; i < closes.length; i++) {
      const predLevel = level + slope;
      const a00 = p00 + 2 * p01 + p11 + q, a01 = p01 + p11, a11 = p11 + q;
      const S = a00 + R, k0 = a00 / S, k1 = a01 / S, err = closes[i] - predLevel;
      level = predLevel + k0 * err; slope = slope + k1 * err;
      p00 = (1 - k0) * a00; p01 = (1 - k0) * a01; p11 = a11 - k1 * a01;
      out.push(slope);
    }
    return out;
  }
  function backtest(cs, idea, risk, opts) {
    const closes = cs.map(x => x.c);
    const slopes = idea === "kalman" ? kalmanSlopes(closes) : null;
    const stopPct = risk === "safe" ? 0.0015 : risk === "bold" ? 0.004 : 0.0025;
    const charge = (opts && opts.charge != null) ? opts.charge : window.TA_DATA.chargePerTrade;
    const protectionBps = (opts && opts.protectionBps != null) ? opts.protectionBps : FILL_DEFAULTS.protectionBps;
    const fillWindowBars = Math.max(1, (opts && opts.fillWindowBars) || FILL_DEFAULTS.fillWindowBars);
    const prot = protectionBps / 10000;
    let pos = null, pendingEntry = null, pendingExit = null, trades = [], dayKey = "";
    let signals = 0, unfilledSignals = 0, unfilledExits = 0;
    const closeAt = (bar, sell, why) => { const gross = sell - pos.entry; const slip = pos.rawEntry * SLIPPAGE + sell * SLIPPAGE; trades.push({ in: pos.t, out: bar.t, buy: pos.entry, sell, gross, charges: charge, slippage: slip, net: gross - charge, why, limit: pos.limit }); pos = null; pendingExit = null; };
    for (let i = 50; i < cs.length; i++) {
      const d = new Date(cs[i].t * 1000).toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
      if (d !== dayKey) {
        if (pendingEntry) { unfilledSignals++; pendingEntry = null; } // day-end cancels entry order
        if (pos && !pendingExit) pendingExit = { limit: cs[i - 1].c * (1 - prot), why: "Day end" };
        dayKey = d;
      }
      if (pendingExit && pos) {
        const sell = limitFill(cs[i], pendingExit.limit, "sell");
        if (sell != null) closeAt(cs[i], sell, pendingExit.why);
        else { unfilledExits++; pendingExit = { limit: cs[i].c * (1 - prot), why: pendingExit.why }; } // re-send at new reference
      }
      if (pendingEntry && !pos) {
        const fill = limitFill(cs[i], pendingEntry.limit, "buy");
        if (fill != null) { pos = { entry: fill, rawEntry: Math.min(cs[i].o, pendingEntry.limit), limit: pendingEntry.limit, t: cs[i].t }; pendingEntry = null; }
        else if (--pendingEntry.barsLeft <= 0) { unfilledSignals++; pendingEntry = null; }
      }
      const s20 = sma(closes, 20, i), s50 = sma(closes, 50, i), r = rsi(closes, 14, i), p = closes[i];
      if (pos && !pendingExit) {
        let why = null;
        if (p <= pos.entry * (1 - stopPct)) why = "Stop-loss hit";
        else if (p >= pos.entry * (1 + stopPct * 2)) why = "Target hit";
        else if (idea === "trend" && s20 < s50) why = "Trend turned down";
        else if (idea === "pullback" && r > 65) why = "Recovered";
        else if (idea === "fade" && r > 55) why = "Back to normal";
        else if (idea === "kalman" && slopes[i] < 0 && slopes[i - 1] >= 0) why = "Kalman slope flipped down";
        if (why && i + 1 < cs.length) pendingExit = { limit: p * (1 - prot), why };
      } else if (!pos && !pendingEntry) {
        let enter = false;
        if (idea === "trend") enter = s20 > s50 && r > 50 && r < 75;
        if (idea === "pullback") enter = s20 > s50 && r < 40;
        if (idea === "breakout") { const hi = Math.max(...closes.slice(i - 24, i)); enter = p > hi && r > 55; }
        if (idea === "fade") enter = r < 30;
        if (idea === "kalman") enter = slopes[i] > 0 && slopes[i - 1] <= 0;
        if (enter && i + 1 < cs.length) { signals++; pendingEntry = { limit: p * (1 + prot), barsLeft: fillWindowBars }; }
      }
    }
    if (pendingEntry) unfilledSignals++;
    if (pos) closeAt(cs[cs.length - 1], cs[cs.length - 1].c * (1 - SLIPPAGE), "Test ended (marked at last close, not a fill)");
    const net = trades.reduce((a, t) => a + t.net, 0), gross = trades.reduce((a, t) => a + t.gross, 0);
    const won = trades.filter(t => t.net > 0).length;
    let eq = 0, peak = 0, worst = 0; trades.forEach(t => { eq += t.net; peak = Math.max(peak, eq); worst = Math.min(worst, eq - peak); });
    return { trades, net, gross, won, worst, charges: trades.length * charge, slippage: trades.reduce((a, t) => a + t.slippage, 0),
      signals, filledSignals: signals - unfilledSignals, unfilledSignals, unfilledExits,
      fillModel: { type: "limit-price-protection", protectionBps, fillWindowBars, partialFills: false,
        label: "Paper only · Limit order with price protection (" + protectionBps + " bps), unfilled signals are not counted as trades and pay no charges. All-or-none fills." } };
  }

  function drawChart(canvas, cs, opts) {
    if (!canvas || !cs || !cs.length) return;

    // Retry if canvas has no dimensions yet (layout not complete)
    const W = canvas.clientWidth, H = canvas.clientHeight;
    if (W < 40 || H < 40) {
      canvas._retry = (canvas._retry || 0) + 1;
      if (canvas._retry < 30) {
        requestAnimationFrame(() => drawChart(canvas, cs, opts));
      }
      return;
    }
    canvas._retry = 0;

    const dpr = window.devicePixelRatio || 1;
    const wantW = Math.round(W * dpr);
    const wantH = Math.round(H * dpr);
    // Reallocate only if size or DPR changed — avoids clear+repaint flicker
    if (canvas.width !== wantW || canvas.height !== wantH) {
      canvas.width = wantW;
      canvas.height = wantH;
    }
    const x = canvas.getContext("2d");
    x.setTransform(dpr, 0, 0, dpr, 0, 0); // reset + scale in one call

    const data = cs.slice(-150);
    const min = Math.min(...data.map(c => c.l));
    const max = Math.max(...data.map(c => c.h));
    const pad = (max - min) * 0.08 || 10;
    const Y = v => H - 24 - (v - min + pad) / (max - min + 2 * pad) * (H - 44);
    const step = (W - 64) / data.length;
    const bw = Math.max(2, step * 0.65);

    // Draw the whole chart clipped to `clipWidth` (for animation reveal)
    function paint(clipWidth) {
      x.clearRect(0, 0, W, H);
      x.save();
      if (clipWidth < W) {
        x.beginPath();
        x.rect(0, 0, clipWidth, H);
        x.clip();
      }

      // Grid + labels
      x.strokeStyle = "rgba(148,180,255,.15)";
      x.fillStyle = "#a9b8d8";
      x.font = "11px system-ui";
      for (let g = 0; g <= 4; g++) {
        const v = min + (max - min) * g / 4, y = Y(v);
        x.beginPath(); x.moveTo(52, y); x.lineTo(W - 8, y); x.stroke();
        x.fillText(v.toFixed(0), 4, y + 4);
      }

      // Candles
      data.forEach((c, i) => {
        const cx = 56 + i * step;
        x.strokeStyle = x.fillStyle = c.c >= c.o ? "#20d9a0" : "#ff6b6b";
        x.beginPath(); x.moveTo(cx, Y(c.h)); x.lineTo(cx, Y(c.l)); x.stroke();
        x.fillRect(cx - bw / 2, Y(Math.max(c.o, c.c)), bw, Math.max(1, Math.abs(Y(c.o) - Y(c.c))));
      });

      // Time labels
      x.fillStyle = "#a9b8d8";
      x.fillText(fmtTime(data[0].t), 52, H - 6);
      const lt = fmtTime(data[data.length - 1].t);
      x.fillText(lt, W - 8 - x.measureText(lt).width, H - 6);

      x.restore();
    }

    // Store last-drawn state so hover tooltip + resize can reuse it
    canvas._chartData = { data, step, bw, Y, W, H, x };
    canvas._chartCs = cs;

    if (opts && opts.animate) {
      const start = performance.now();
      const DURATION = 450;
      const frame = now => {
        const t = Math.min(1, (now - start) / DURATION);
        // ease-out cubic for nicer feel
        const eased = 1 - Math.pow(1 - t, 3);
        paint(W * eased);
        if (t < 1) requestAnimationFrame(frame);
      };
      requestAnimationFrame(frame);
    } else {
      paint(W);
    }
  }

  /* Hover tooltip: show OHLC for the candle under the mouse. */
  function attachChartHover(canvas) {
    if (!canvas || canvas._hoverAttached) return;
    canvas._hoverAttached = true;

    const tip = document.createElement("div");
    tip.className = "chart-tip";
    tip.style.display = "none";
    const wrap = canvas.closest(".chart-wrap") || canvas.parentElement;
    if (wrap) { wrap.style.position = "relative"; wrap.appendChild(tip); }

    canvas.addEventListener("mousemove", e => {
      const st = canvas._chartData;
      if (!st) return;
      const rect = canvas.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const chartLeft = 56, chartRight = st.W - 8;
      if (mx < chartLeft || mx > chartRight) { tip.style.display = "none"; return; }
      const idx = Math.min(st.data.length - 1, Math.max(0, Math.floor((mx - chartLeft) / (chartRight - chartLeft) * st.data.length)));
      const c = st.data[idx];
      tip.innerHTML = `<b>${fmtTime(c.t)}</b><br>O ${c.o.toFixed(0)} · H ${c.h.toFixed(0)}<br>L ${c.l.toFixed(0)} · C <b class="${c.c >= c.o ? "pos" : "neg"}">${c.c.toFixed(0)}</b>`;
      tip.style.display = "block";
      tip.style.left = (mx + 14) + "px";
      tip.style.top = "10px";
    });
    canvas.addEventListener("mouseleave", () => { tip.style.display = "none"; });
  }

  /* Resize handler: redraw any visible charts with the cached data. */
  async function redrawVisibleCharts() {
    const visible = [...document.querySelectorAll("canvas.chart")].filter(c => c.offsetParent !== null);
    if (!visible.length) return;
    try {
      const cs = await loadData(); // cached, resolves fast
      visible.forEach(c => { drawChart(c, cs, { animate: false }); pulseLatestCandle(c); }); // no animation on resize; pulse follows new geometry
    } catch (e) {}
  }

  /* Live pulse: green dot on the latest candle to show "current bar". */
  function pulseLatestCandle(canvas) {
    const st = canvas._chartData;
    if (!st) return;
    const last = st.data[st.data.length - 1];
    const lx = 56 + (st.data.length - 1) * st.step + st.step / 2;
    const ly = st.Y(last.c);
    let el = canvas.parentElement.querySelector(".chart-pulse");
    if (!el) {
      el = document.createElement("div");
      el.className = "chart-pulse";
      const wrap = canvas.closest(".chart-wrap") || canvas.parentElement;
      if (wrap) { wrap.style.position = "relative"; wrap.appendChild(el); }
    }
    el.style.left = (canvas.offsetLeft + lx) + "px";
    el.style.top = (canvas.offsetTop + ly - 6) + "px";
  }
  /* Credit-spread guard (paper calculator only, manual premiums).
     Lot/expiry checked Dec 2026: NIFTY lot 65, weekly expiry Tuesday;
     SENSEX weekly expiry Thursday, lot 20 for Dec 2026 expiries and
     25 for Jan 2027+ expiries. Exchanges revise these — verify the
     contract before any real decision. No orders can be placed here. */
  const INSTRUMENTS = {
    NIFTY: { step: 50, expiryDay: 2, expiryName: "Tuesday", lotFor: () => 65 },
    SENSEX: { step: 100, expiryDay: 4, expiryName: "Thursday", lotFor: expiryISO => (expiryISO && expiryISO >= "2027-01-01") ? 25 : 20 }
  };
  function istParts(now) {
    const d = now ? new Date(now.toLocaleString("en-US", { timeZone: "Asia/Kolkata" })) : istNow();
    const iso = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    return { day: d.getDay(), mins: d.getHours() * 60 + d.getMinutes(), iso };
  }
  /* Options brokerage presets, checked Dec 2026 against published broker
     tariffs: Zerodha/Angel One/Fyers standard/Upstox all flat Rs20 per
     executed options order; Fyers Prime Rs15. Estimates only — verify
     your broker's current charges. STT on options sell premium is
     0.15% from 1 Apr 2026; exchange txn approx NSE 0.03553% / BSE
     0.0325% of premium. */
  const BROKERS = {
    zerodha: { name: "Zerodha", perOrder: 20 },
    angel: { name: "Angel One", perOrder: 20 },
    fyers: { name: "Fyers (standard)", perOrder: 20 },
    fyers_prime: { name: "Fyers Prime", perOrder: 15 },
    upstox: { name: "Upstox", perOrder: 20 },
    custom: { name: "Custom", perOrder: 20 }
  };
  /* Custom per-order fee: Rs0 is a valid intentional fee, so never use
     a falsy fallback. Empty / NaN / negative input falls back. */
  function readPerOrderFee(raw, fallback = 20) {
    if (raw == null) return fallback;
    if (typeof raw === "string" && raw.trim() === "") return fallback;
    const n = Number(raw);
    return Number.isFinite(n) && n >= 0 ? n : fallback;
  }
  /* Auto-filled spot belongs to one instrument; switching instrument
     clears it so strikes are never computed from a stale spot of the
     other index. A manually typed spot is user intent: preserved. */
  function spotAfterInstrumentChange(state, instrument) {
    if (state && state.source === "auto" && state.instrument !== instrument)
      return { value: "", source: "manual", instrument: null, cleared: true };
    return { value: state ? state.value : "", source: state ? state.source : "manual",
             instrument: state ? state.instrument : null, cleared: false };
  }
  /* Next weekly expiry ISO (IST) for lot selection — no hardcoded date. */
  function nextExpiryISO(instrument, now) {
    const inst = INSTRUMENTS[instrument] || INSTRUMENTS.NIFTY;
    const d = now ? new Date(new Date(now).toLocaleString("en-US",{timeZone:"Asia/Kolkata"})) : istNow();
    let add = (inst.expiryDay - d.getDay() + 7) % 7;
    if (add === 0 && d.getHours()*60+d.getMinutes() > 930) add = 7;
    d.setDate(d.getDate()+add);
    return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");
  }
  function spreadCosts(buyPremium, sellPremium, lot, slippagePts = 1.5, perOrder = 20, instrument = "SENSEX") {
    const buyVal = buyPremium * lot, sellVal = sellPremium * lot, turnover = buyVal + sellVal;
    const brokerage = perOrder * 4, stt = 0.0015 * sellVal;
    const exchange = (instrument === "NIFTY" ? 0.0003553 : 0.000325) * turnover;
    const sebi = turnover * 10 / 1e7, stamp = 0.00003 * buyVal;
    const gst = 0.18 * (brokerage + exchange + sebi), slippage = slippagePts * lot * 4;
    return { brokerage, stt, exchange, sebi, stamp, gst, slippage, total: brokerage + stt + exchange + sebi + stamp + gst + slippage };
  }
  function creditSpread(o, now) {
    const inst = INSTRUMENTS[o.instrument] || INSTRUMENTS.SENSEX;
    const lot = inst.lotFor(o.expiryISO);
    const width = Math.abs(o.shortStrike - o.longStrike);
    const credit = o.shortPremium - o.longPremium;
    const maxLoss = (width - credit) * lot, maxProfit = credit * lot;
    const broker = BROKERS[o.broker] || BROKERS.zerodha;
    const perOrder = o.broker === "custom" ? readPerOrderFee(o.brokerPerOrder, broker.perOrder) : broker.perOrder;
    const costs = spreadCosts(o.longPremium, o.shortPremium, lot, 1.5, perOrder, o.instrument);
    const costPct = maxProfit > 0 ? costs.total / maxProfit : 1;
    const breakeven = o.direction === "bull_put" ? o.shortStrike - credit : o.shortStrike + credit;
    const p = istParts(now), reasons = [];
    if (!(width > 0) || !(o.capital > 0)) reasons.push("Enter valid strikes and capital");
    if (!Number.isFinite(credit) || !Number.isFinite(o.shortPremium) || !Number.isFinite(o.longPremium)) reasons.push("Premiums must be numbers");
    if (credit <= 0) reasons.push("Credit is not positive — this is not a credit spread");
    else if (credit < 8) reasons.push("Credit below 8 points — too thin after charges");
    if (maxProfit > 0 && costPct > 0.15) reasons.push("Estimated costs are " + Math.round(costPct * 100) + "% of max profit (limit 15%)");
    if (maxLoss > o.capital * (o.buffer ?? 0.7)) reasons.push("Max loss " + fmtINR(maxLoss) + " exceeds " + Math.round((o.buffer ?? 0.7) * 100) + "% of capital");
    const notes = [];
    if (o.planning) notes.push("Planning mode: session/expiry checks ignored — paper only, recheck in market hours");
    else {
      if (o.expiryISO && o.expiryISO === p.iso) reasons.push("Expiry day — entry blocked by TradeALGO rules");
      else if (p.day === inst.expiryDay && !o.expiryISO) reasons.push("Today is " + inst.expiryName + " (weekly expiry day) — entry blocked");
      if (p.day < 1 || p.day > 5 || p.mins < 555 || p.mins > 930) reasons.push("Market closed now (IST) — paper maths only");
      else if (p.mins < 615 || p.mins > 690) reasons.push("Outside entry window 10:15–11:30 IST");
    }
    return { lot, width, credit, maxLoss, maxProfit, breakeven, costs, costPct, reasons, notes, brokerName: broker.name, perOrder, deployable: reasons.length === 0, expiryName: inst.expiryName };
  }
  /* Strike suggestion from a spot price: ATM rounded to the strike step,
     short strike 2 steps out-of-the-money, long strike 2 more steps out
     (width = 2 steps). Suggestion only — premiums stay manual. */
  function suggestStrikes(spot, instrument, direction) {
    const inst = INSTRUMENTS[instrument] || INSTRUMENTS.SENSEX;
    const atm = Math.round(spot / inst.step) * inst.step;
    const dir = direction === "bear_call" ? 1 : -1;
    return { atm, shortStrike: atm + dir * 2 * inst.step, longStrike: atm + dir * 4 * inst.step, step: inst.step };
  }
  /* Capital-fit example, computed from lot/step — gross width x lot is
     the loss before any credit, so it is an upper bound, not a promise. */
  function capitalFitExample(capital = 10000, buffer = 0.7, expiryISO = "") {
    return ["SENSEX", "NIFTY"].map(name => {
      const inst = INSTRUMENTS[name], lot = inst.lotFor(expiryISO);
      const grossMaxLoss = 2 * inst.step * lot, limit = capital * buffer; // 2-step default width
      return { instrument: name, lot, step: inst.step, grossMaxLoss, limit, fits: grossMaxLoss <= limit };
    });
  }
  /* Delayed spot for strike suggestion. NIFTY reuses the existing candle
     feed; SENSEX uses the same Yahoo delayed chart source. Never live. */
  async function loadSpot(instrument) {
    if (instrument !== "SENSEX") {
      const cs = await loadData();
      const last = cs[cs.length - 1];
      return { spot: last.c, at: last.t, label: source + " — delayed, not live" };
    }
    const url = "https://query1.finance.yahoo.com/v8/finance/chart/%5EBSESN?range=1d&interval=5m&includePrePost=false";
    const j = await tryFetch(url, x => x);
    const res = j && j.chart && j.chart.result && j.chart.result[0];
    const closes = res && res.indicators && res.indicators.quote && res.indicators.quote[0].close;
    const ts = res && res.timestamp;
    if (!closes || !ts) throw new Error("no SENSEX spot");
    for (let i = closes.length - 1; i >= 0; i--)
      if (closes[i] != null) return { spot: closes[i], at: ts[i], label: "Yahoo Finance delayed — not live" };
    throw new Error("no SENSEX spot");
  }

  /* --- Synthetic options spread backtest (Black-Scholes modelled premiums).
     No historical option premium data is available, so premiums are
     MODELLED from spot + IV estimate. Synthetic/modelled, NOT real
     premiums, NOT real fills. Costs + slippage counted, signal bar ->
     entry next bar open, exit hold/stop/target/day-end. OOS = last 40%. */
  function normCdf(x){ return 0.5*(1+Math.tanh(0.7978845608*x*(1+0.044715*x*x))); }
  function bsPrice(spot, strike, years, iv, type, rate=0.065){
    if(!(spot>0&&strike>0)) return 0;
    const intrinsic = type==="put" ? Math.max(strike-spot,0) : Math.max(spot-strike,0);
    if(years<=0||iv<=0) return intrinsic;
    const sq=iv*Math.sqrt(years), d1=(Math.log(spot/strike)+(rate+iv*iv/2)*years)/sq, d2=d1-sq;
    return type==="put"
      ? strike*Math.exp(-rate*years)*normCdf(-d2)-spot*normCdf(-d1)
      : spot*normCdf(d1)-strike*Math.exp(-rate*years)*normCdf(d2);
  }
  const clamp=(v,a,b,d)=>{const n=Number(v);return Number.isFinite(n)?Math.min(b,Math.max(a,n)):d;};
  /* Validate/clamp AI-generated strategy JSON. Anything invalid -> null. */
  function parseAiStrategy(j){
    if(!j||typeof j!=="object"||!String(j.name||"").trim()) return null;
    return { name:String(j.name).trim().slice(0,60),
      direction: j.direction==="bear_call"?"bear_call":"bull_put",
      otmSteps:Math.round(clamp(j.otmSteps,1,4,2)), widthSteps:Math.round(clamp(j.widthSteps,1,4,2)),
      ivPct:clamp(j.ivPct,8,30,13), holdBars:Math.round(clamp(j.holdBars,6,60,24)),
      stopPctOfMaxLoss:clamp(j.stopPctOfMaxLoss,20,80,50),
      targetPctOfCredit:clamp(j.targetPctOfCredit,30,90,60),
      rationale:String(j.rationale||"").slice(0,240) };
  }

  /* Validate a rationale-check response from the AI. Shape:
     {verdict: "matches"|"mismatch"|"unclear", explanation: "string"}
     Anything invalid -> null. */
  function parseRationaleCheck(j) {
    if (!j || typeof j !== "object" || Array.isArray(j)) return null;
    if (!["matches", "mismatch", "unclear"].includes(j.verdict)) return null;
    if (typeof j.explanation !== "string" || !j.explanation.trim()) return null;
    return { verdict: j.verdict, explanation: j.explanation.trim().slice(0, 300) };
  }

  /* Validate AI strategy-review response. Shape:
     {verdict: "reject"|"caution"|"promising", explanation, nextSteps[]} */
  function parseValidation(j) {
    if (!j || typeof j !== "object" || Array.isArray(j)) return null;
    if (!["reject", "caution", "promising"].includes(j.verdict)) return null;
    if (typeof j.explanation !== "string" || !j.explanation.trim()) return null;
    if (!Array.isArray(j.nextSteps)) return null;
    return {
      verdict: j.verdict,
      explanation: j.explanation.trim().slice(0, 400),
      nextSteps: j.nextSteps.filter(s => typeof s === "string").slice(0, 4).map(s => s.slice(0, 120))
    };
  }
  /* Compact NIFTY indicator snapshot for the rationale-check prompt.
     Only NIFTY has candle data in this site; SENSEX returns null. */
  async function marketSummary(instrument) {
    if (instrument !== "NIFTY") return null;
    try {
      const cs = await loadData();
      const closes = cs.map(x => x.c);
      const last = closes.length - 1;
      const s20 = sma(closes, 20, last), s50 = sma(closes, 50, last);
      const r14 = rsi(closes, 14, last);
      const tail = closes.slice(-24);
      const trend = tail[tail.length - 1] > tail[0] ? "rising" : "falling";
      const dayKey = new Date(cs[last].t * 1000).toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" });
      const dayBars = cs.filter(c => new Date(c.t * 1000).toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" }) === dayKey);
      const dayRange = dayBars.length
        ? Math.max(...dayBars.map(c => c.h)) - Math.min(...dayBars.map(c => c.l))
        : null;
      return [
        "SMA20=" + (s20 != null ? s20.toFixed(0) : "n/a"),
        "SMA50=" + (s50 != null ? s50.toFixed(0) : "n/a"),
        "RSI14=" + (r14 != null ? r14.toFixed(0) : "n/a"),
        "last24=" + trend,
        "dayRange=" + (dayRange != null ? dayRange.toFixed(0) : "n/a")
      ].join(" ");
    } catch (e) { return null; }
  }
  /* Statistical + AI-ready strategy validation.
     The AI review is separate (server-side) — this only computes the
     deterministic checks. Returns { strategy, full, checks[], overallScore }. */
  function validateStrategy(cs, strategy) {
    const full = backtest(cs, strategy.idea, strategy.risk);
    const checks = [];

    // 1. Sample size — enough trades to trust the result
    const n = full.trades.length;
    checks.push({
      id: "sample_size",
      pass: n >= 30,
      level: n >= 30 ? "green" : n >= 10 ? "yellow" : "red",
      note: n + " trades — " + (n >= 30 ? "meaningful sample" : n >= 10 ? "thin, needs 30+" : "too few to trust")
    });

    // 2. OOS split — tune on 70%, judge on 30% the strategy never saw
    if (cs.length < 150) {
      checks.push({ id: "oos", pass: false, level: "yellow",
        note: "Dataset too short for OOS (" + cs.length + " bars, need 150+)" });
    } else {
      const split = Math.floor(cs.length * 0.7);
      const oosStart = Math.max(0, split - 50); // 50-bar warmup drawn from in-sample
      const inS = backtest(cs.slice(0, split), strategy.idea, strategy.risk);
      const oos = backtest(cs.slice(oosStart), strategy.idea, strategy.risk);
      const enoughOos = oos.trades.length >= 3;
      checks.push({
        id: "oos",
        pass: enoughOos && oos.net >= 0,
        level: !enoughOos ? "yellow" : oos.net >= 0 ? "green" : "red",
        note: "In-sample: " + inS.trades.length + " tr, ₹" + inS.net +
              " · OOS: " + oos.trades.length + " tr, ₹" + oos.net
      });
    }

    // 3. Cost sensitivity — 2x charges still positive? If not, edge too thin
    const dbl = backtest(cs, strategy.idea, strategy.risk, { charge: (window.TA_DATA.chargePerTrade || 61) * 2 });
    checks.push({
      id: "cost_sensitivity",
      pass: dbl.net >= 0,
      level: dbl.net >= 0 ? "green" : full.net >= 0 ? "yellow" : "red",
      note: "At 2x charges: ₹" + dbl.net + " (was ₹" + full.net + ") — " +
            (dbl.net >= 0 ? "survives higher costs" : "edge is cost-fragile")
    });

    // 4. Robustness — do other risk styles also win?
    const others = ["safe", "normal", "bold"].filter(r => r !== strategy.risk);
    const otherResults = others.map(r => backtest(cs, strategy.idea, r));
    const allPositive = otherResults.every(r => r.net >= 0);
    const anyPositive = otherResults.some(r => r.net >= 0);
    checks.push({
      id: "robustness",
      pass: allPositive,
      level: allPositive ? "green" : anyPositive ? "yellow" : "red",
      note: others.map((r, i) => r + ": ₹" + otherResults[i].net).join(" · ")
    });

    // 5. Trade concentration — biggest win shouldn't dominate the total.
    // Only meaningful when net is positive; on a losing strategy the
    // ratio is nonsense (and all-losses would fake a green pass).
    if (full.net <= 0) {
      checks.push({ id: "concentration", pass: false, level: "yellow",
        note: "Not meaningful — strategy is losing overall (net ₹" + full.net + ")" });
    } else {
      const biggestWin = full.trades.reduce((m, t) => Math.max(m, t.net), 0);
      const conc = biggestWin / full.net;
      checks.push({
        id: "concentration",
        pass: conc <= 0.5,
        level: conc <= 0.5 ? "green" : "yellow",
        note: "Biggest win is " + Math.round(conc * 100) + "% of net profit" +
              (conc > 0.5 ? " — result depends on one trade" : "")
      });
    }

    return {
      strategy,
      full,
      checks,
      overallScore: checks.filter(c => c.pass).length + "/" + checks.length
    };
  }
  function optionsSpreadBacktest(cs, o={}){
    const inst=INSTRUMENTS[o.instrument]||INSTRUMENTS.NIFTY, lot=inst.lotFor(o.expiryISO||nextExpiryISO(o.instrument||"NIFTY"));
    const dir=o.direction==="bear_call"?"bear_call":"bull_put", type=dir==="bull_put"?"put":"call";
    const otm=o.otmSteps??2, widthSteps=o.widthSteps??2, iv=(o.ivPct??13)/100;
    const hold=o.holdBars??24, capital=o.capital??10000;
    const slipPts=1.5, trades=[]; let pos=null, pending=false, dayKey="";
    const spreadVal=(spot,years)=>{ // cost to close = short prem - long prem
      return bsPrice(spot,pos.shortK,years,iv,type)-bsPrice(spot,pos.longK,years,iv,type); };
    for(let i=50;i<cs.length;i++){
      const d=new Date(cs[i].t*1000).toLocaleDateString("en-CA",{timeZone:"Asia/Kolkata"});
      const yearsLeft=Math.max(0,(2-((cs[i].t-(pos?pos.entryT:cs[i].t))/86400))/365);
      // Deliberate: first bar of a new day is never an entry (avoids
      // opening-range noise / stale overnight signal); pending resets.
      if(d!==dayKey){ if(pos){ closePos(cs[i-1],i-1,"Day end"); } pending=false; dayKey=d; }
      if(pending&&!pos){
        const spot=cs[i].o, atm=Math.round(spot/inst.step)*inst.step, sgn=dir==="bull_put"?-1:1;
        const shortK=atm+sgn*otm*inst.step, longK=shortK+sgn*widthSteps*inst.step;
        const shortPremEntry=bsPrice(spot,shortK,2/365,iv,type);
        const longPremEntry=bsPrice(spot,longK,2/365,iv,type);
        const creditPts=Math.max(0,(shortPremEntry-longPremEntry)-2*slipPts);
        // Capital gate (1.4): skip spreads whose max loss exceeds capital.
        if((Math.abs(shortK-longK)-creditPts)*lot <= capital)
          pos={i,t:cs[i].t,entryT:cs[i].t,shortK,longK,shortPremEntry,longPremEntry,credit:creditPts};
        pending=false;
      } else if(pos){
        const val=spreadVal(cs[i].c,yearsLeft)+2*slipPts;
        const pnlPts=pos.credit-val, width=Math.abs(pos.shortK-pos.longK);
        const maxLossPts=Math.max(1,width-pos.credit);
        if(pnlPts<=-maxLossPts*(o.stopPctOfMaxLoss??50)/100) closePos(cs[i],i,"Stop-loss (modelled)");
        else if(pos.credit>0&&pnlPts>=pos.credit*(o.targetPctOfCredit??60)/100) closePos(cs[i],i,"Target (modelled)");
        else if(i-pos.i>=hold) closePos(cs[i],i,"Hold time over");
      } else if(i+1<cs.length) pending=true; // enter next bar, one spread per day-ish
      function closePos(bar,idx,why){
        if(!pos) return;
        const yrs=Math.max(0,(2-(bar.t-pos.entryT)/86400)/365);
        const shortExit=bsPrice(bar.c,pos.shortK,yrs,iv,type);
        const longExit=bsPrice(bar.c,pos.longK,yrs,iv,type);
        const val=Math.max(0,shortExit-longExit)+2*slipPts;
        const gross=(pos.credit-val)*lot;
        // Gross leg costs: STT on sell side (short entry + long exit),
        // turnover = all 4 leg premiums. spreadCosts(buy,sell) with
        // buy=longEntry+shortExit, sell=shortEntry+longExit, slippage
        // already in credit/val so 0 here.
        const costs=spreadCosts(pos.longPremEntry+shortExit,pos.shortPremEntry+longExit,lot,0,20,o.instrument||"NIFTY").total;
        trades.push({in:pos.t,out:bar.t,shortK:pos.shortK,longK:pos.longK,credit:+pos.credit.toFixed(2),closeVal:+val.toFixed(2),gross,charges:costs,net:gross-costs,why,synthetic:true});
        pos=null;
      }
    }
    if(pos){ const b=cs[cs.length-1];
      const shortExit=bsPrice(b.c,pos.shortK,0,iv,type), longExit=bsPrice(b.c,pos.longK,0,iv,type);
      const val=Math.max(0,shortExit-longExit)+2*slipPts, gross=(pos.credit-val)*lot;
      const costs=spreadCosts(pos.longPremEntry+shortExit,pos.shortPremEntry+longExit,lot,0,20,o.instrument||"NIFTY").total;
      trades.push({in:pos.t,out:b.t,shortK:pos.shortK,longK:pos.longK,credit:+pos.credit.toFixed(2),closeVal:+val.toFixed(2),gross,charges:costs,net:gross-costs,why:"Test ended",synthetic:true}); }
    const split=trades.length>=5?Math.floor(trades.length*0.6):trades.length; // <5 trades: no meaningful OOS, all in-sample
    const agg=ts=>({trades:ts.length,net:ts.reduce((a,t)=>a+t.net,0),won:ts.filter(t=>t.net>0).length});
    const all=agg(trades), oos=agg(trades.slice(split));
    let eq=0,peak=0,worst=0; trades.forEach(t=>{eq+=t.net;peak=Math.max(peak,eq);worst=Math.min(worst,eq-peak);});
    return {synthetic:true,label:"MODELLED premiums (Black-Scholes, IV "+Math.round(iv*100)+"%) — synthetic, not real option prices or fills",
      instrument:o.instrument||"NIFTY",direction:dir,lot,capital,trades,net:all.net,won:all.won,worst,
      charges:trades.reduce((a,t)=>a+t.charges,0),oos,oosNote:trades.length>=5?"":"insufficient trades for OOS",inSample:agg(trades.slice(0,split))};
  }
  return { loadData, bsPrice, nextExpiryISO, parseAiStrategy, parseRationaleCheck, parseValidation, marketSummary, validateStrategy, optionsSpreadBacktest, loadSpot, readPerOrderFee, spotAfterInstrumentChange, suggestStrikes, capitalFitExample, BROKERS, marketOpen, fmtINR, signed, fmtTime, fmtDate, sma, rsi, backtest, limitFill, FILL_DEFAULTS, drawChart, creditSpread, INSTRUMENTS, attachChartHover, pulseLatestCandle, redrawVisibleCharts, startLivePolling, stopLivePolling, lastFetchAge, fmtAge, get source() { return source; } };
})();
