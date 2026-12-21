/* TradeALGO Memecoin Scanner Bot — PAPER SIMULATION ONLY.
   Free public DexScreener API. No wallet, no keys, no live orders, ever.
   Scores are a filter, not a prediction. Memecoins can rug to zero. */
window.TA_MEMEBOT = (() => {
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const KEY = "ta_memebot_paper_v1";
  const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {balance:30, open:null, log:[]}; } catch { return {balance:30, open:null, log:[]}; } };
  const save = s => localStorage.setItem(KEY, JSON.stringify(s));

  function scorePair(p, now) {
    const liq = p.liquidity?.usd || 0, vol1 = p.volume?.h1 || 0, fdv = p.fdv || 0;
    const buys = p.txns?.h1?.buys || 0, sells = p.txns?.h1?.sells || 0;
    const ch1 = p.priceChange?.h1 ?? 0, price = parseFloat(p.priceUsd || "0");
    const ageH = p.pairCreatedAt ? (now - p.pairCreatedAt) / 3.6e6 : 999;
    const flags = [];
    if (!price) flags.push("no price");
    if (liq < 10000) flags.push("liquidity under $10k");
    if (fdv && liq && fdv / liq > 50) flags.push("FDV/liquidity over 50x");
    if (sells > buys * 2 && sells > 20) flags.push("sells dominate buys");
    if (ageH < 1/6) flags.push("under 10 minutes old");
    if (ch1 > 300) flags.push("already pumped +300% in 1h");
    let s = 0;
    s += Math.min(25, Math.max(0, (Math.log10(Math.max(liq,1)) - 4) * 12.5));       // liquidity $10k→0, $1M→25
    s += Math.min(20, liq ? (vol1 / liq) * 20 : 0);                                 // 1h volume vs liquidity
    s += buys + sells ? (buys / (buys + sells)) * 15 : 0;                           // buy pressure
    s += ageH >= 1 && ageH <= 72 ? 15 : ageH > 72 ? 8 : ageH * 10;                  // age sweet spot
    s += ch1 >= -10 && ch1 <= 60 ? 15 : ch1 > 60 && ch1 <= 150 ? 7 : 2;             // momentum, not mania
    s += fdv && liq ? Math.max(0, 10 - (fdv / liq) / 5) : 0;                        // FDV/liquidity
    return {score: Math.round(s), flags, liq, vol1, fdv, buys, sells, ch1, price, ageH,
            symbol: p.baseToken?.symbol || "?", name: p.baseToken?.name || "",
            chain: p.chainId || "", url: p.url || "#", addr: p.baseToken?.address || ""};
  }

  async function scan() {
    const [boosts, profiles] = await Promise.all([
      fetch("https://api.dexscreener.com/token-boosts/top/v1").then(r => r.json()).catch(() => []),
      fetch("https://api.dexscreener.com/token-profiles/latest/v1").then(r => r.json()).catch(() => []),
    ]);
    const seen = new Set(), tokens = [];
    for (const t of [...(boosts||[]), ...(profiles||[])]) {
      if (t.chainId && t.tokenAddress && !seen.has(t.tokenAddress)) { seen.add(t.tokenAddress); tokens.push(t); }
      if (tokens.length >= 14) break;
    }
    const now = Date.now(), rows = [];
    await Promise.all(tokens.map(async t => {
      try {
        const d = await fetch("https://api.dexscreener.com/latest/dex/tokens/" + t.tokenAddress).then(r => r.json());
        const pairs = (d.pairs || []).filter(p => p.chainId === t.chainId);
        if (!pairs.length) return;
        const best = pairs.sort((a,b) => (b.liquidity?.usd||0) - (a.liquidity?.usd||0))[0];
        rows.push(scorePair(best, now));
      } catch {}
    }));
    return rows.sort((a,b) => b.score - a.score);
  }

  function paperStep(rows) {
    const st = load(), notes = [];
    if (st.open) {
      const cur = rows.find(r => r.addr === st.open.addr);
      if (cur && cur.price) {
        const pct = (cur.price / st.open.entry - 1) * 100;
        if (pct <= -14 || pct >= 30) {
          const pnl = st.open.size * pct / 100;
          st.balance += pnl;
          st.log.unshift({t: Date.now(), symbol: st.open.symbol, entry: st.open.entry, exit: cur.price,
                          pct: +pct.toFixed(1), pnl: +pnl.toFixed(2), why: pct <= -14 ? "stop -14%" : "target +30%"});
          notes.push(`Closed paper trade ${st.open.symbol}: ${pct.toFixed(1)}% (${pnl >= 0 ? "+" : ""}$${pnl.toFixed(2)} fake money).`);
          st.open = null;
        } else notes.push(`Open paper trade: ${st.open.symbol} at ${pct >= 0 ? "+" : ""}${pct.toFixed(1)}% (stop -14%, target +30%).`);
      } else notes.push(`Open paper trade: ${st.open.symbol} — price not in this scan, holding.`);
    }
    if (!st.open && st.balance >= 10) {
      const pick = rows.find(r => r.score >= 65 && !r.flags.length);
      if (pick) {
        st.open = {symbol: pick.symbol, addr: pick.addr, entry: pick.price, size: 10, score: pick.score, t: Date.now()};
        notes.push(`Opened paper trade: $10 fake money into ${pick.symbol} (score ${pick.score}). Stop -14%, target +30%.`);
      } else notes.push("No token scored 65+ without red flags. No paper trade — doing nothing is the bot's main job.");
    }
    save(st);
    return {st, notes};
  }

  const fmt$ = n => "$" + Number(n||0).toLocaleString("en-US", {maximumFractionDigits: 0});
  function render(rows, st, notes) {
    const tr = rows.map(r => `<tr>
      <td><a href="${esc(r.url)}" target="_blank" rel="noopener"><b>${esc(r.symbol)}</b></a><br><span class="sub">${esc(r.chain)} · ${r.ageH < 1 ? Math.round(r.ageH*60)+"m" : r.ageH.toFixed(1)+"h"} old</span></td>
      <td><b class="${r.score >= 65 && !r.flags.length ? "pos" : ""}">${r.score}/100</b></td>
      <td class="num">${fmt$(r.liq)}</td><td class="num">${fmt$(r.vol1)}</td>
      <td class="num">${r.buys}/${r.sells}</td>
      <td class="num ${r.ch1 >= 0 ? "pos" : "neg"}">${r.ch1 >= 0 ? "+" : ""}${r.ch1.toFixed(1)}%</td>
      <td class="num">${r.fdv && r.liq ? (r.fdv/r.liq).toFixed(1)+"x" : "—"}</td>
      <td>${r.flags.length ? `<span class="pill" style="color:#ff9d9d">REJECT: ${esc(r.flags.join(", "))}</span>` : `<span class="pill green">passes filters</span>`}</td></tr>`).join("");
    const log = st.log.slice(0, 10).map(l => `<tr><td>${new Date(l.t).toLocaleString("en-IN")}</td><td><b>${esc(l.symbol)}</b></td>
      <td class="num ${l.pct >= 0 ? "pos" : "neg"}">${l.pct >= 0 ? "+" : ""}${l.pct}%</td>
      <td class="num ${l.pnl >= 0 ? "pos" : "neg"}">${l.pnl >= 0 ? "+" : ""}$${l.pnl}</td><td>${esc(l.why)}</td></tr>`).join("");
    return `<div class="card" style="margin-top:14px"><h3>Paper bot — $30 fake balance, now $${st.balance.toFixed(2)}</h3>
      ${notes.map(n => `<p class="sub" style="font-size:15px">${esc(n)}</p>`).join("")}
      <p class="sub">Rules: score 65+, no red flags, one paper trade at a time, $10 per trade, stop -14%, target +30%. Saved in your browser only.</p></div>
     <div class="card" style="margin-top:14px"><h3>Scan results — real DexScreener data, ${new Date().toLocaleTimeString("en-IN")} IST</h3>
      <div class="tablewrap"><table><tr><th>Token</th><th>Score</th><th>Liquidity</th><th>Volume 1h</th><th>Buys/Sells 1h</th><th>Price 1h</th><th>FDV/Liq</th><th>Verdict</th></tr>${tr}</table></div></div>
     ${log ? `<div class="card" style="margin-top:14px"><h3>Paper trade log</h3><div class="tablewrap"><table><tr><th>Closed</th><th>Token</th><th>Move</th><th>Fake P&amp;L</th><th>Why</th></tr>${log}</table></div></div>` : ""}`;
  }

  return {scan, paperStep, render, scorePair};
})();
