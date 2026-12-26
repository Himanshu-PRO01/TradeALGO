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
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 8000);
    try {
      const r = await fetch(yahooUrl(host), {
        headers: { "User-Agent": "Mozilla/5.0", Accept: "application/json" },
        cf: { cacheTtl: 300, cacheEverything: true },
        signal: ctrl.signal
      });
      if (!r.ok) { lastErr = "upstream " + r.status; continue; }
      const candles = parseYahoo(await r.json());
      const last = candles[candles.length - 1];
      return Response.json(
        { source: "Yahoo Finance delayed", candles, lastPrice: last.c, lastCandleTime: last.t },
        { headers: { "Cache-Control": "public, max-age=300" } }
      );
    } catch (e) { lastErr = String(e && e.message || e); }
    finally { clearTimeout(timer); }
  }
  return Response.json({ error: lastErr }, { status: 502 });
}


/* ---- Nvidia AI chat (/api/ai) ----
   Key sirf Cloudflare environment variable NVIDIA_API_KEY se aati hai.
   Key code, zip, GitHub ya browser me kabhi nahi hoti. */
const AI_SYSTEM_PROMPT = [
  "You are the TradeALGO paper-only assistant.",
  "Reply in simple Hinglish or simple English, matching the user's language. Keep it short and clear.",
  "Explain strategy ideas, risk, position sizing, charges, backtesting and paper trading.",
  "Never guarantee profit. Never say any strategy is sure-shot or will definitely earn money.",
  "Never advise placing a live/real-money order. TradeALGO live orders are OFF; suggest testing and paper trading first.",
  "Use only numbers explicitly provided in the user context. Do not invent prices, candles, returns, win rates or market state.",
  "Market data on TradeALGO is delayed Yahoo Finance data, not a live tick. Say this when price/market timing matters.",
  "This is education, not personalised financial advice. Mention risk when relevant.",
  "Do not show thinking or reasoning. Give the final answer only, in at most 120 words."
].join(" ");
const AI_RATE = new Map(); // best-effort per-isolate limit; Cloudflare isolates alag ho sakte hain

function aiJson(body, status = 200) {
  return Response.json(body, { status, headers: { "Cache-Control": "no-store" } });
}

function aiRateLimited(request) {
  const ip = request.headers.get("CF-Connecting-IP") || request.headers.get("X-Forwarded-For") || "unknown";
  const now = Date.now(), windowMs = 10 * 60 * 1000, max = 10;
  const hits = (AI_RATE.get(ip) || []).filter(t => now - t < windowMs);
  if (hits.length >= max) { AI_RATE.set(ip, hits); return true; }
  hits.push(now); AI_RATE.set(ip, hits);
  if (AI_RATE.size > 1000) { // purani entries saaf karo, memory bandhi rahe
    for (const [k, v] of AI_RATE) if (!v.some(t => now - t < windowMs)) AI_RATE.delete(k);
  }
  return false;
}

function textFromAiValue(v) {
  if (!v) return "";
  if (typeof v === "string") return v.trim();
  if (Array.isArray(v)) return v.map(textFromAiValue).filter(Boolean).join("\n").trim();
  if (typeof v === "object")
    return textFromAiValue(v.text || v.content || v.value || v.output_text || "");
  return "";
}

/* Reasoning models kabhi thinking process hi bhej dete hain
   ("Here's a thinking process...") — user ko sirf final jawab dikhe.
   Content hamesha pehle; reasoning sirf content khaali ho tab,
   aur thinking hissa kaat kar. Safai ke baad kuch na bache toh
   khaali return karo taaki agla model try ho — leak se behtar hai. */
function cleanAiAnswer(raw, unbounded) {
  let t = String(raw || "").trim();
  // Model kabhi hamara /no_think marker jawab ke end me echo kar deta hai
  t = t.replace(/(?:\s*\/no_think\b[.!]?)+\s*$/i, "").trim();
  if (!t) return "";
  t = t.replace(/<\s*(think|thinking|reasoning|thought)\s*>[\s\S]*?<\s*\/\s*\1\s*>/gi, "").trim();
  t = t.replace(/<\s*\/?\s*(think|thinking|reasoning|thought)\s*>/gi, "").trim();
  // Final marker mile toh uske baad wala hi jawab
  const marker = /(?:^|\n)\s*(?:\*\*)?\s*(final\s+answer|final\s+response|final|answer|jawab)\s*(?:\*\*)?\s*[:\-]\s*/gi;
  let last=null,m; while((m=marker.exec(t))!==null) last=m;
  if (last && /draft|critique|attempt|check|thinking|reasoning/i.test(t.slice(0,last.index)))
    t=t.slice(last.index+last[0].length).trim();
  // Draft/Critique/Attempt/Check type meta paragraphs hamesha hatao,
  // chahe thinking-start ho ya na ho. Bullet/final saaf paras rakho.
  const metaHead=/^(?:[-*•]\s*)?(?:\d+\s*[.)]\s*)?(?:\*\*)?\s*(analy[sz]e|identify|draft|critique|attempt|check|thinking|thought|reasoning|analysis|plan|revision|review|self[-\s]?check|internal|note\s+to\s+self)\b[^:\n]{0,60}?(?:\*\*)?\s*[:\-.)]/i;
  const metaPara=/^(here'?s\s+(a\s+)?(thinking|thought|reasoning|draft)|thinking\s+process|thought\s+process|let\s+me\s+(think|draft|check)|let'?s\s+(think|draft|check)|i\s+(need|should|will|must)\s+to\s+(think|analy[sz]e|consider|draft|check|answer|respond|explain)|we\s+(need|should|must)\s+to\s+(answer|respond|explain|draft|check)|the\s+user\s+(is\s+asking|asks|wants)|first[,:\s]+(i|we|let)|step\s*\d+\s*[:.)])/i;
  const paras=t.split(/\n\s*\n/).map(x=>x.trim()).filter(Boolean);
  const kept=[];
  for (const para of paras) {
    // Para ke andar meta-labelled lines bhi kaato, baaki lines rakho
    const lines=para.split(/\n/).filter(line=>!metaHead.test(line.trim()));
    const cleaned=lines.join("\n").trim();
    if (!cleaned) continue;
    if (metaHead.test(cleaned) || metaPara.test(cleaned)) continue;
    // Meta shabdon se bhara para (draft/critique baar-baar) bhi chhodo,
    // jab tak wo bullet list na ho
    const metaHits=(cleaned.match(/\b(draft|critique|attempt|self[-\s]?check)\b/gi)||[]).length;
    const isBullet=/^[-*•]\s/m.test(cleaned);
    if (metaHits>=2 && !isBullet) continue;
    kept.push(cleaned);
  }
  // Agar kuch meta tha aur saaf paras bache, wahi jawab; sab meta toh khaali
  if (kept.length!==paras.length) t=kept.join("\n\n").trim();
  if (!t) return "";
  // Leak phir bhi bacha ho (Analyze User Input / thinking process type)
  // toh poora jawab reject — agla model try hoga, leak user tak nahi jayega.
  if (/analy[sz]e\s+(the\s+)?user\s+input|thinking\s+process|thought\s+process|chain[-\s]of[-\s]thought|identify\s+(the\s+)?key\s+points/i.test(t)) return "";
  const words=t.split(/\s+/);
  if (!unbounded && words.length>120) {
    let cut=words.slice(0,120).join(" ");
    const end=Math.max(cut.lastIndexOf(". "),cut.lastIndexOf("! "),cut.lastIndexOf("? "),cut.lastIndexOf("। "));
    t=end>200?cut.slice(0,end+1):cut.replace(/[\s,;:]+$/,"")+"…";
  }
  return t.replace(/^\*\*\s*/,"").replace(/\s*\*\*$/,"").replace(/(?:\s*\/no_think\b[.!]?)+\s*$/i,"").trim();
}

function extractAiAnswer(j, unbounded) {
  const choice = j && j.choices && j.choices[0];
  const msg = choice && choice.message;
  const delta = choice && choice.delta;
  const contentCandidates = [
    msg && msg.content,
    delta && delta.content,
    msg && msg.text,
    delta && delta.text,
    choice && choice.text,
    j && j.output_text,
    j && j.response,
    j && j.answer
  ];
  for (const c of contentCandidates) {
    const t = cleanAiAnswer(textFromAiValue(c), unbounded);
    if (t) return t;
  }
  // Reasoning sirf tab, jab content bilkul khaali ho — aur saaf karke.
  const reasoningCandidates = [
    msg && msg.reasoning_content,
    delta && delta.reasoning_content,
    msg && msg.reasoning,
    delta && delta.reasoning
  ];
  for (const c of reasoningCandidates) {
    const t = cleanAiAnswer(textFromAiValue(c), unbounded);
    if (t) return t;
  }
  return "";
}

/* Upstream kabhi stream:false par bhi SSE (data: {...}) bhej deta hai —
   use bhi parse karo: har chunk ke delta jodo. */
function parseAiBody(raw, unbounded) {
  const text = String(raw || "");
  try { return { json: JSON.parse(text), streamed: "", kind: "json" }; } catch {}
  let streamed = "", streamedReasoning = "", last = null, chunks = 0;
  for (const line of text.split(/\r?\n/)) {
    const m = line.match(/^data:\s*(.+)$/);
    if (!m || m[1].trim() === "[DONE]") continue;
    try {
      const j = JSON.parse(m[1]);
      last = j; chunks++;
      const ch = j && j.choices && j.choices[0];
      const d = (ch && (ch.delta || ch.message)) || {};
      streamed += (typeof d.content === "string" ? d.content : textFromAiValue(d.content)) || "";
      streamedReasoning += (typeof d.reasoning_content === "string" ? d.reasoning_content : textFromAiValue(d.reasoning_content)) || (typeof d.reasoning === "string" ? d.reasoning : textFromAiValue(d.reasoning)) || "";
    } catch {}
  }
  if (chunks) return { json: last, streamed: cleanAiAnswer(streamed, unbounded) || cleanAiAnswer(streamedReasoning, unbounded), kind: "sse:" + chunks };
  return { json: null, streamed: "", kind: "unparsed" };
}

/* Safe debug shape: sirf keys, finish_reason aur lengths —
   answer ka text ya key kabhi nahi. */
function aiDebugShape(j, raw, kind) {
  const keys = o => (o && typeof o === "object" && !Array.isArray(o)) ? Object.keys(o).slice(0, 30) : [];
  const len = v => textFromAiValue(v).length;
  const choice = j && Array.isArray(j.choices) ? j.choices[0] : null;
  const msg = choice && choice.message;
  const delta = choice && choice.delta;
  return {
    kind: kind || "json",
    rawLength: String(raw || "").length,
    topKeys: keys(j),
    choices: j && Array.isArray(j.choices) ? j.choices.length : 0,
    choiceKeys: keys(choice),
    messageKeys: keys(msg),
    deltaKeys: keys(delta),
    finishReason: (choice && (choice.finish_reason || choice.finishReason)) || null,
    upstreamModel: (j && typeof j.model === "string") ? j.model.slice(0, 80) : null,
    usageKeys: keys(j && j.usage),
    contentLengths: {
      messageContent: len(msg && msg.content),
      reasoningContent: len(msg && msg.reasoning_content),
      deltaContent: len(delta && delta.content),
      deltaReasoning: len(delta && delta.reasoning_content),
      choiceText: len(choice && choice.text),
      outputText: len(j && j.output_text)
    }
  };
}

// Balanced-brace JSON extraction: rationale me "{1,2}" jaise brace pair ho
// toh non-greedy regex pehle } pe truncate kar deta tha (Codex #93).
// String literals ke andar ke braces count nahi hote.
/* A candidate is accepted only when it has the strategy shape. A prose
   schema/example object that happens to parse must not be shown as the
   generated strategy (Codex #96). */
function isStrategyCandidate(o) {
  if (!o || typeof o !== "object" || Array.isArray(o)) return false;
  if (typeof o.name !== "string" || !o.name.trim()) return false;
  if (/^(string|name|strategy|strategyName|example|placeholder|sample|title|text|untitled)$/i.test(o.name.trim())) return false;
  if (o.direction !== "bull_put" && o.direction !== "bear_call") return false;
  return ["otmSteps","widthSteps","ivPct","holdBars","stopPctOfMaxLoss","targetPctOfCredit"]
    .some(k => typeof o[k] === "number" && Number.isFinite(o[k]));
}
function isRationaleCandidate(o) {
  if (!o || typeof o !== "object" || Array.isArray(o)) return false;
  if (!["matches", "mismatch", "unclear"].includes(o.verdict)) return false;
  if (typeof o.explanation !== "string" || !o.explanation.trim()) return false;
  return true;
}
function isValidatorCandidate(o) {
  if (!o || typeof o !== "object" || Array.isArray(o)) return false;
  if (!["otmSteps","widthSteps","ivPct","holdBars","stopPctOfMaxLoss","targetPctOfCredit"].includes(o.field)) return false;
  if (typeof o.newValue !== "number" || !Number.isFinite(o.newValue)) return false;
  return typeof o.reason === "string" && o.reason.trim().length > 0;
}
function extractBalancedJson(text, isValid) {
  const ok = s => { try { const o = JSON.parse(s); return !isValid || isValid(o); } catch { return false; } };
  let found = null;            // keep the LAST valid candidate, not the first
  let from = 0;
  while (true) {
    const start = text.indexOf("{", from);
    if (start < 0) return found;
    let depth = 0, inStr = false, esc = false;
    for (let i = start; i < text.length; i++) {
      const c = text[i];
      if (inStr) {
        if (esc) esc = false;
        else if (c === "\\") esc = true;
        else if (c === '"') inStr = false;
      } else if (c === '"') inStr = true;
      else if (c === "{") depth++;
      else if (c === "}" && --depth === 0) {
        const slice = text.slice(start, i + 1);
        if (ok(slice)) found = slice;
        break;
      }
    }
    from = start + 1;
  }
}

/* ---- Compliance checker (coach, not oracle) ----
   Nvidia sirf user ke stated rules ko stated facts se check karta hai.
   Prediction, signal ya profit promise bilkul nahi. Deterministic
   guardrails LLM verdict ko override kar sakte hain (fail-closed):
   daily stop / profit lock / trade count / expiry / averaging-down
   jaise hard rules code me bhi check hote hain, sirf model par nahi. */
function isComplianceCandidate(o) {
  if (!o || typeof o !== "object" || Array.isArray(o)) return false;
  if (typeof o.allowed !== "boolean") return false;
  if (!Array.isArray(o.violations) || o.violations.some(v => typeof v !== "string")) return false;
  return typeof o.reason === "string" && o.reason.trim().length > 0;
}
function complianceNum(v, fallback, lo, hi) {
  const n = Number(v);
  return Number.isFinite(n) ? Math.min(hi, Math.max(lo, n)) : fallback;
}
function normalizeComplianceInput(body) {
  const rules = (body && body.rules) || {}, account = (body && body.account) || {}, trade = (body && body.trade) || {};
  return {
    rules: {
      dailyMaxLoss: complianceNum(rules.dailyMaxLoss, 300, 1, 1000000),
      dailyProfitLock: complianceNum(rules.dailyProfitLock, 250, 0, 1000000),
      maxTradesPerDay: Math.floor(complianceNum(rules.maxTradesPerDay, 1, 1, 50)),
      maxRiskPerTrade: complianceNum(rules.maxRiskPerTrade, 0, 0, 1000000),
      noExpiryDay: rules.noExpiryDay !== false,
      neverAverageDown: rules.neverAverageDown !== false
    },
    account: {
      pnlToday: complianceNum(account.pnlToday, 0, -1000000, 1000000),
      tradesToday: Math.floor(complianceNum(account.tradesToday, 0, 0, 1000)),
      isExpiryDay: account.isExpiryDay === true
    },
    trade: {
      description: String(trade.description || trade.instrument || "").trim().slice(0, 300),
      maxLoss: complianceNum(trade.maxLoss, 0, 0, 1000000),
      isExpiryDay: trade.isExpiryDay === true,
      averagingDown: trade.averagingDown === true
    }
  };
}
function deterministicComplianceViolations(input) {
  const { rules, account, trade } = input, out = [];
  if (account.pnlToday <= -rules.dailyMaxLoss)
    out.push("Daily max loss already hit: Rs" + Math.abs(account.pnlToday) + " lost vs Rs" + rules.dailyMaxLoss + " cap — stop for today.");
  else if (account.pnlToday < 0 && trade.maxLoss > 0 && -account.pnlToday + trade.maxLoss > rules.dailyMaxLoss)
    out.push("Worst case breaks daily cap: Rs" + Math.abs(account.pnlToday) + " already lost + Rs" + trade.maxLoss + " max loss exceeds Rs" + rules.dailyMaxLoss + " daily max loss.");
  if (rules.dailyProfitLock > 0 && account.pnlToday >= rules.dailyProfitLock)
    out.push("Daily profit lock reached: +Rs" + account.pnlToday + " vs +Rs" + rules.dailyProfitLock + " lock — stop and keep the profit.");
  if (account.tradesToday >= rules.maxTradesPerDay)
    out.push("Trade limit reached: " + account.tradesToday + " trade(s) today vs max " + rules.maxTradesPerDay + " per day.");
  if (rules.noExpiryDay && (account.isExpiryDay || trade.isExpiryDay))
    out.push("Expiry-day trade blocked by your no-expiry-day rule.");
  if (rules.neverAverageDown && trade.averagingDown)
    out.push("Averaging down blocked by your never-average-down rule.");
  if (rules.maxRiskPerTrade > 0 && trade.maxLoss > rules.maxRiskPerTrade)
    out.push("Max loss Rs" + trade.maxLoss + " exceeds your per-trade risk cap Rs" + rules.maxRiskPerTrade + ".");
  return out;
}
function compliancePrompt(input) {
  return "You are a rule-compliance checker, not an advisor and not a predictor. " +
    "Check ONLY whether the proposed paper trade violates the user's stated rules, using ONLY the facts below. " +
    "Never predict market direction, never promise profit, never suggest a different trade. " +
    "Facts: " + JSON.stringify(input) + " " +
    "Reply ONLY valid JSON, no markdown: {\"allowed\":true|false,\"violations\":[\"each broken rule, short\"],\"reason\":\"max 40 words\"}. " +
    "If no stated rule is broken, allowed=true and violations=[].";
}

async function aiApi(request, env) {
  if (request.method !== "POST") return aiJson({ error: "Method not allowed" }, 405);
  const url = new URL(request.url);
  const origin = request.headers.get("Origin");
  const fetchSite = request.headers.get("Sec-Fetch-Site");
  if (!(origin === url.origin || fetchSite === "same-origin"))
    return aiJson({ error: "Forbidden" }, 403);
  if (!env || !env.NVIDIA_API_KEY) return aiJson({ error: "AI key not configured" }, 503);
  if (aiRateLimited(request)) return aiJson({ error: "Too many AI requests. Please try again in a few minutes." }, 429);
  if (!(request.headers.get("Content-Type") || "").includes("application/json"))
    return aiJson({ error: "JSON body required" }, 400);

  if (Number(request.headers.get("Content-Length")) > 16000) // bytes: 4000 chars max 4B each (UTF-8)
    return aiJson({ error: "Question too long" }, 413);
  let body;
  try {
    const text = await request.text();
    if (text.length > 4000) return aiJson({ error: "Question too long" }, 413);
    body = JSON.parse(text || "{}");
  } catch { return aiJson({ error: "Invalid JSON" }, 400); }

  const complianceMode = body.mode === "compliance";
  const question = String(body.question || body.message || (complianceMode ? "compliance check" : "")).trim();
  const context = String(body.context || "").trim().slice(0, 1200);
  if (question.length < 3) return aiJson({ error: "Please write your question first." }, 400);
  if (question.length > 800) return aiJson({ error: "Question too long (max 800 characters)" }, 413);

  const strategyMode = body.mode === "strategy";
  const rationaleMode = body.mode === "rationale";
  const validatorMode = body.mode === "validate";
  const jsonMode = strategyMode || complianceMode || rationaleMode || validatorMode;
  const complianceInput = complianceMode ? normalizeComplianceInput(body) : null;
  if (complianceMode && !complianceInput.trade.description)
    return aiJson({ error: "Describe the proposed paper trade first." }, 400);
  const hardViolations = complianceMode ? deterministicComplianceViolations(complianceInput) : [];
  const capIn = Math.min(100000, Math.max(1000, Number(body.capital) || 10000));
  const instIn = body.instrument === "NIFTY" ? "NIFTY" : "SENSEX";
  const deadline = Date.now() + 22000; // overall cap: pehle 25s x 6 models = 150s timeout hota tha
  const stratPrompt = "Generate ONE defined-risk credit-spread paper strategy idea for " + instIn + " with capital Rs" + capIn + ". Reply ONLY valid JSON, no markdown: {\"name\":string,\"direction\":\"bull_put\"|\"bear_call\",\"otmSteps\":1-4,\"widthSteps\":1-4,\"ivPct\":8-30,\"holdBars\":6-60,\"stopPctOfMaxLoss\":20-80,\"targetPctOfCredit\":30-90,\"rationale\":\"max 40 words, no profit promise\"}. Paper only, unproven, max loss must fit capital.";
  const rationalePrompt = [
    "You are the TradeALGO rationale check.",
    "Your ONLY job: decide if the user's stated reason for taking this trade is consistent with the actual market data provided in the context.",
    "Do NOT predict. Do NOT advise for or against the trade. Do NOT say 'you should' or 'I recommend'.",
    "Verdicts:",
    "- matches: rationale cites something verifiable in the data and the data agrees",
    "- mismatch: rationale contradicts what the data shows (e.g. claims uptrend when SMA20<SMA50)",
    "- unclear: rationale is vague, emotional, or unverifiable ('feels right', 'hoping for bounce', 'heard on Twitter')",
    "Reply ONLY this JSON, no markdown, no prose, no code fences: {\"verdict\":\"matches\"|\"mismatch\"|\"unclear\",\"explanation\":\"one sentence, max 40 words, Hinglish ok\"}",
    "Be specific — cite the actual indicator or value. Never guarantee profit or say 'sure-shot'."
  ].join(" ");
  const validatorPrompt = [
    "You are the TradeALGO strategy validator.",
    "The context gives a defined-risk credit-spread strategy's parameters and its modelled backtest result with deterministic gate outcomes.",
    "Suggest exactly ONE parameter change that might improve out-of-sample behaviour. Do NOT predict profit. Do NOT promise improvement — the site will re-backtest your suggestion and reject it if out-of-sample does not improve.",
    "Reply ONLY this JSON, no markdown: {\"field\":\"otmSteps\"|\"widthSteps\"|\"ivPct\"|\"holdBars\"|\"stopPctOfMaxLoss\"|\"targetPctOfCredit\",\"newValue\":number,\"reason\":\"max 40 words, no profit promise\"}",
    "Ranges: otmSteps 1-4, widthSteps 1-4, ivPct 8-30, holdBars 6-60, stopPctOfMaxLoss 20-80, targetPctOfCredit 30-90."
  ].join(" ");
  let userText;
  if (complianceMode) {
    userText = compliancePrompt(complianceInput);
  } else if (strategyMode) {
    userText = stratPrompt;
  } else if (validatorMode) {
    userText = validatorPrompt +
      "\n\nStrategy + backtest facts (only these may be used):\n" + context +
      "\n\nUser request:\n" + question;
  } else if (rationaleMode) {
    userText = rationalePrompt +
      "\n\nTradeALGO context (only these facts may be used):\n" + context +
      "\n\nUser's stated rationale (what they say):\n" + question;
  } else {
    userText = context
      ? "TradeALGO context (only these numbers may be used):\n" + context + "\n\nUser question:\n" + question
      : question;
  }
  // Free hosted models badalte rehte hain (purana llama-3.1-8b Aug 2026 me
  // deprecated ho gaya tha) — isliye fallback chain: ek model 400/404/410
  // de toh agla try karo. NVIDIA_MODEL set ho toh wo sabse pehle.
  const models = [...new Set([
    env.NVIDIA_MODEL,
    "nvidia/nemotron-3.5-lightning-30b-a3b",
    "minimaxai/minimax-m3.1-flash",
    "z-ai/glm-5.3-flash"
  ].filter(Boolean))];
  let upstreamStatus = 0;
  const attempts = [];
  for (const model of models) {
    // Nemotron reasoning leak karta hai ("Analyze User Input...") —
    // /no_think + enable_thinking:false se thinking band karne ki koshish.
    // kwargs support na ho toh 400 par bina kwargs dobara try.
    const isNemotron = /nemotron/i.test(model);
    const variants = isNemotron ? [true, false] : [false];
    for (const withKwargs of variants) {
    const controller = new AbortController();
    const remain = deadline - Date.now(); if (remain < 1500) break;
    const timer = setTimeout(() => controller.abort(), Math.min(9000, remain));
    try {
      const payload = {
        model,
        messages: [
          { role: "system", content: AI_SYSTEM_PROMPT + (isNemotron ? " /no_think" : "") },
          { role: "user", content: userText + (isNemotron ? "\n/no_think" : "") }
        ],
        temperature: complianceMode ? 0.2 : strategyMode ? 0.7 : 0.4,
        max_tokens: strategyMode ? 550 : 350,
        stream: false
      };
      if (withKwargs) payload.chat_template_kwargs = { enable_thinking: false };
      const r = await fetch("https://integrate.api.nvidia.com/v1/chat/completions", {
        method: "POST",
        signal: controller.signal,
        headers: {
          "Authorization": "Bearer " + env.NVIDIA_API_KEY,
          "Content-Type": "application/json",
          "Accept": "application/json"
        },
        body: JSON.stringify(payload)
      });
      upstreamStatus = r.status;
      if (!r.ok) {
        // Model gaya/available nahi (400/404/410/422) ya upstream busy/transient 5xx (500/502/503/504)
        // toh agla model; key galat (401/403) ho toh ruk jao.
        if (withKwargs && [400, 422].includes(r.status)) continue; // bina kwargs retry
        if ([400, 404, 410, 422, 500, 502, 503, 504].includes(r.status)) break; // agla model
        return aiJson({ error: "AI service unavailable right now", upstreamStatus, debug: attempts[attempts.length - 1] || null, attempts }, 502);
      }
      const raw = await r.text().catch(() => "");
      const parsed = parseAiBody(raw, jsonMode);
      const answer = parsed.streamed || extractAiAnswer(parsed.json, jsonMode);
      attempts.push({ model, status: r.status, ...aiDebugShape(parsed.json, raw, parsed.kind) });
      if (answer && complianceMode) {
        const jsonText = extractBalancedJson(answer, isComplianceCandidate);
        let verdict = null; try { verdict = jsonText && JSON.parse(jsonText); } catch {}
        if (verdict) {
          const aiViolations = [...new Set(verdict.violations
            .map(v => String(v).slice(0, 160)))].filter(v => !hardViolations.includes(v)).slice(0, 6);
          const violations = [...new Set([...hardViolations, ...aiViolations])].slice(0, 6);
          const allowed = verdict.allowed === true && violations.length === 0;
          return aiJson({ compliance: { allowed, violations,
              hardViolations: hardViolations.slice(0, 6), aiViolations,
              reason: String(verdict.reason).slice(0, 240) },
            source: "Nvidia AI + deterministic rule guard", model,
            label: "Rule check only — no prediction, paper only, no profit guarantee" });
        }
        break; // bad JSON: agla model
      }
      if (answer && strategyMode) {
        const jsonText = extractBalancedJson(answer, isStrategyCandidate);
        let strat = null; try { strat = jsonText && JSON.parse(jsonText); } catch {}
        if (strat) return aiJson({ strategy: strat, source: "Nvidia AI", model, label: "AI-generated, unproven — paper only, no profit guarantee" });
        break; // bad JSON: agla model
      }
      if (answer && rationaleMode) {
        const jsonText = extractBalancedJson(answer, isRationaleCandidate);
        let rat = null; try { rat = jsonText && JSON.parse(jsonText); } catch {}
        if (rat) return aiJson({ rationale: rat, source: "Nvidia AI", model, label: "AI-generated review — paper only, no profit guarantee" });
        break; // bad JSON: agla model
      }
      if (answer && validatorMode) {
        const jsonText = extractBalancedJson(answer, isValidatorCandidate);
        let sug = null; try { sug = jsonText && JSON.parse(jsonText); } catch {}
        if (sug) return aiJson({ suggestion: sug, source: "Nvidia AI", model, label: "AI-suggested tweak — re-backtested before acceptance, paper only, no profit guarantee" });
        break;
      }
      if (answer) return aiJson({ answer: answer.slice(0, 1500), source: "Nvidia AI", model });
      // 200 but empty/leak-rejected — agla model try karo; debug attempts me hai.
      break;
    } catch { upstreamStatus = upstreamStatus || 0; break; }
    finally { clearTimeout(timer); }
    }
  }
  if (complianceMode && hardViolations.length)
    return aiJson({ compliance: { allowed: false, violations: hardViolations.slice(0, 6),
        hardViolations: hardViolations.slice(0, 6), aiViolations: [],
        reason: "Blocked by your stated rules (deterministic check; AI explanation unavailable)." },
      source: "Deterministic rule guard", label: "Rule check only — no prediction, paper only, no profit guarantee" });
  return aiJson({ error: "AI service unavailable right now", upstreamStatus, debug: attempts[attempts.length - 1] || null, attempts }, 502);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/api/nifty") return request.method === "GET" ? niftyApi() : aiJson({ error: "Method not allowed" }, 405);
    if (url.pathname === "/api/ai") return aiApi(request, env);
    if (url.pathname.startsWith("/api/"))
      return Response.json({ error: "not found" }, { status: 404 });
    return env.ASSETS.fetch(request);
  }
};
