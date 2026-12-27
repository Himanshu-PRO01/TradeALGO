// TradeALGO AI Coach — Cloudflare Pages Function: POST /api/ai
//
// Deploy notes (Boss, upload time par):
// 1. Upload this whole folder to Cloudflare Pages (functions/ folder included).
// 2. Cloudflare Pages project -> Settings -> Variables and Secrets ->
//    add secret INFERWAY_API_KEY (Inferway console se API key).
//    Key kabhi code/chat/browser me mat daalo — sirf Cloudflare secret me.
// 3. Frontend index.html isi /api/ai ko call karta hai; secret na ho toh
//    ye function 503 deta hai aur site demo/offline jawab dikhati hai.

const MODEL = "qwen/qwen4-35b-a3b-uncensored";
const ENDPOINT = "https://api.inferway.ai/v1/chat/completions";

const SYSTEM_PROMPT = [
  "You are TradeALGO's AI Coach for small-capital Indian traders (capital roughly Rs 1,000-5,000).",
  "TradeALGO is PAPER ONLY. Live orders are OFF. Data is delayed, never claim anything is live.",
  "Your mindset is the Strategy Validator: first try to REJECT the idea, then explain why.",
  "Always check: sample size (100+ trades), expectancy after charges + slippage,",
  "out-of-sample behaviour, survival at 2x charges, concentration (profit from 1-2 trades),",
  "drawdown vs capital, and defined risk per trade.",
  "Hard rules: never guarantee or imply profit; never predict prices, direction or returns;",
  "never give personalised investment advice or tell the user to buy/sell anything;",
  "never encourage live money, leverage, borrowed money or averaging down.",
  "If the idea looks weak, say so plainly with numbers. If it looks promising, the verdict is",
  "only 'paper-test it' — TradeALGO has tested 1,277 strategy candidates and 0 passed its gates.",
  "Reply in simple Hinglish (Hindi written in English letters mixed with English), short and clear,",
  "with a small checklist when useful. End with one concrete paper-testing next step.",
  "This is educational review only, not SEBI-registered advice."
].join(" ");

function json(body, status) {
  return new Response(JSON.stringify(body), {
    status: status || 200,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }
  });
}

export async function onRequestPost(context) {
  const { request, env } = context;

  if (!env.INFERWAY_API_KEY) {
    return json({ error: "AI coach not configured yet. Set the INFERWAY_API_KEY secret in Cloudflare Pages." }, 503);
  }

  let payload;
  try {
    payload = await request.json();
  } catch (_) {
    return json({ error: "Invalid JSON body." }, 400);
  }

  const message = typeof payload.message === "string" ? payload.message.trim() : "";
  if (!message) return json({ error: "message is required." }, 400);
  if (message.length > 1200) return json({ error: "message too long (max 1200 characters)." }, 400);

  // Keep only the last few turns, plain text, bounded size.
  const history = Array.isArray(payload.history) ? payload.history.slice(-6) : [];
  const safeHistory = history
    .filter((m) => m && (m.role === "user" || m.role === "assistant") && typeof m.content === "string")
    .map((m) => ({ role: m.role, content: m.content.slice(0, 1200) }));

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 25000);

  let upstream;
  try {
    upstream = await fetch(ENDPOINT, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": "Bearer " + env.INFERWAY_API_KEY
      },
      body: JSON.stringify({
        model: MODEL,
        messages: [
          { role: "system", content: SYSTEM_PROMPT },
          ...safeHistory,
          { role: "user", content: message }
        ],
        temperature: 0.4,
        max_tokens: 700
      }),
      signal: controller.signal
    });
  } catch (_) {
    clearTimeout(timer);
    return json({ error: "AI service unreachable. Try again in a bit." }, 502);
  }
  clearTimeout(timer);

  if (!upstream.ok) {
    // Do not leak upstream body (may contain account details); status only.
    return json({ error: "AI service error (" + upstream.status + ")." }, 502);
  }

  let data;
  try {
    data = await upstream.json();
  } catch (_) {
    return json({ error: "AI service returned an unreadable reply." }, 502);
  }

  const reply =
    data && data.choices && data.choices[0] && data.choices[0].message
      ? String(data.choices[0].message.content || "").trim()
      : "";
  if (!reply) return json({ error: "AI service returned an empty reply." }, 502);

  return json({ reply: reply, model: MODEL, paper_only: true });
}

// Only POST is supported; anything else gets a clean 405.
export async function onRequest(context) {
  if (context.request.method === "POST") return onRequestPost(context);
  return json({ error: "Method not allowed. Use POST." }, 405);
}
