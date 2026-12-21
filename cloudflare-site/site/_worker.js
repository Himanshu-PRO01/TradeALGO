/* TradeALGO — Cloudflare Pages advanced-mode worker.
   Zip-upload deploy par functions/ compile nahi hota, lekin _worker.js
   chalta hai — isliye /api/nifty yahan hai. Baaki sab static files.
   Real Yahoo Finance delayed data; fake price kabhi nahi. */

const YAHOO_HOSTS = ["query1", "query2"];
const yahooUrl = h =>
  "https://" + h + ".finance.yahoo.com/v8/finance/chart/%5ENSEI?range=1mo&interval=5m&includePrePost=false";

function parseYahoo(j) {
  const res = j && j.chart && j.chart.result && j.chart.result[0];
  if (!res) throw new Error("no data");
  const ts = res.timestamp || [];
  const q = (res.indicators && res.indicators.quote && res.indicators.quote[0]) || {};
  const now = Date.now() / 1000 + 600;
  const candles = [];
  for (let i = 0; i < ts.length; i++) {
    const c = q.close && q.close[i];
    if (c == null || ts[i] > now) continue;
    // sirf 09:15–15:25 IST bars (15:30 ke baad wale padding bars hatao)
    const d = new Date(ts[i] * 1000);
    const istMins = ((d.getUTCHours() + 5) % 24) * 60 + d.getUTCMinutes() + 30;
    if (istMins >= 930 || istMins < 555) continue;
    candles.push({ t: ts[i], o: q.open[i], h: q.high[i], l: q.low[i], c });
  }
  if (candles.length < 50) throw new Error("too few candles");
  return candles;
}

async function niftyApi() {
  let lastErr = "fetch failed";
  for (const host of YAHOO_HOSTS) {
    try {
      const r = await fetch(yahooUrl(host), {
        headers: { "User-Agent": "Mozilla/5.0", Accept: "application/json" },
        cf: { cacheTtl: 300, cacheEverything: true }
      });
      if (!r.ok) { lastErr = "upstream " + r.status; continue; }
      const candles = parseYahoo(await r.json());
      const last = candles[candles.length - 1];
      return Response.json(
        { source: "Yahoo Finance delayed", candles, lastPrice: last.c, lastCandleTime: last.t },
        { headers: { "Cache-Control": "public, max-age=300" } }
      );
    } catch (e) { lastErr = String(e && e.message || e); }
  }
  return Response.json({ error: lastErr }, { status: 502 });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/api/nifty") return niftyApi();
    if (url.pathname.startsWith("/api/"))
      return Response.json({ error: "not found" }, { status: 404 });
    return env.ASSETS.fetch(request);
  }
};
