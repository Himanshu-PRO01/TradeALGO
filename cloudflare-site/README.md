# TradeALGO — Cloudflare Website (poori site, 28 pages)

Live: https://tradealgo.pages.dev · Paper trading only · Live orders OFF 🔒

## Files — kya kahan hai (edit guide)

| File | Kya hai | Kab edit karo |
|---|---|---|
| `site/assets/data.js` | **Saare numbers** (paper record, rules, capital) | Paper record update karna ho — sirf ye file |
| `site/assets/pages.js` | Har page ka asal text + buttons | Page ka headline/button badalna ho |
| `site/assets/content.js` | Har page ka bharpur extra content (checklist, table, FAQ) | Page par aur jaankari jodni/badli ho |
| `site/assets/style.css` | Dark glass design, colors | Color/design badalna ho (`:root` me colors) |
| `site/index.html` | Sidebar menu + page list | Naya page menu me jodna ho |
| `site/assets/engine.js` | Real data load + strategy test maths | Sirf jab data/test logic badalna ho |
| `site/assets/app.js` | Buttons ka kaam, page routing | Naye page ke button jodne hon |
| `site/_worker.js` | **Price feed API (`/api/nifty`)** + static files | Zip deploy par bhi chalta hai — yehi asal feed hai |
| `site/functions/api/nifty.js` | Wahi API, Git/Wrangler deploy ke liye | `_worker.js` badlo toh ye bhi badlo |
| `site/functions/api/ai.js` | Nvidia AI chat API (`/api/ai`), Git/Wrangler deploy ke liye | `_worker.js` ke AI hisse ke saath same rakho |

**Golden rules:** fake number kabhi mat likho · Yahoo delayed data ko LIVE kabhi mat bolo — Delayed / last-session label ·
live orders hamesha OFF · paper record sirf audit ledger se.

## Price feed kaise kaam karta hai (21 Dec 2026 fix)
Jad ye thi: dashboard zip-upload par `functions/` compile nahi hota, isliye
`/api/nifty` live par tha hi nahi aur price "—" dikh raha tha.
Ab teen parat hain, sab real Yahoo Finance delayed data:
1. `site/_worker.js` — zip deploy par bhi `/api/nifty` chalta hai (query1→query2 fallback, 5-min cache)
2. Browser race — site API, direct Yahoo (query1/query2) aur 3 public proxy ek saath;
   jo pehle sahi candles de wahi jeet-ta hai (`site/assets/engine.js`)
3. Sab fail → last good real data browser cache se, saaf "Cached real data" label ke saath.
   Cache bhi na ho toh page saaf bolta hai "data could not load" — fake price kabhi nahi.


## Nvidia AI chat setup (AI Strategy Agent page)
AI chat ka code ready hai (`POST /api/ai`), lekin **key site/code me nahi hai**.
Owner ko ek baar Cloudflare me key lagani hai:

1. Cloudflare dashboard → Workers & Pages → `tradealgo` project → **Settings** →
   **Environment variables**
2. **Production** ke liye variable add karo: naam `NVIDIA_API_KEY`,
   value apni Nvidia API key, aur **Encrypt / Secret** wala option on rakho
3. (Optional) Model badalna ho toh `NVIDIA_MODEL` add karo; na lagao toh
   fallback chain chalegi (`minimaxai/minimax-m3.1-flash` → `moonshotai/kimi-k3.1-pro` →
   `z-ai/glm-5.3-flash` → `nvidia/nemotron-3.5-bolt-e4b` →
   `nvidia/nemotron-3.5-lightning-30b-a3b` (nemotron aakhir me — reasoning leak zyada)).
   Model 200 dekar bhi khaali content bheje toh code reasoning/text
   variants padh kar agla model try karta hai.
   ⚠️ Purana default `meta/llama-3.1-8b-instruct` Aug 2026 me deprecated
   ho gaya tha — wahi 502 ki jad thi. Free models badalte rehte hain,
   isliye ek model fail ho toh code khud agla try karta hai
4. Save karke site **redeploy** karo (Create deployment → zip upload → Deploy),
   phir `#aiagent` page par question poochh kar test karo

⚠️ Key **chat me, GitHub me, code me ya zip me kabhi mat daalo** — sirf Cloudflare
ke encrypted environment variable me. Key na lagi ho toh page saaf bolta hai
"AI key abhi configured nahi hai" aur rule-based suggester chalta rehta hai.
AI sirf samjhata hai: profit guarantee nahi, live order advice nahi, paper only.

## Deploy karna (3 tareeke)

**A. Dashboard zip upload (sabse easy):**
Cloudflare dashboard → Workers & Pages → `tradealgo` project → Create deployment →
`tradealgo-site.zip` upload → Deploy.

**B. GitHub se auto-deploy:**
⚠️ Cloudflare ka rule: jo Pages project Direct Upload (zip) se bana hai, wo baad me
Git se connect **nahi** ho sakta. Auto-deploy ke liye **naya Git-connected project**
banana padega — purana `tradealgo` project tab tak chalta rahega, delete mat karo.
1. Source GitHub repo `Himanshu-PRO01/TradeALGO` me `cloudflare-site/` folder me hai
2. Cloudflare dashboard → Workers & Pages → Create application → Continue to Pages →
   Import an existing Git repository → `Himanshu-PRO01/TradeALGO` chuno
3. Project name naya rakho (jaise `tradealgo-git` — `tradealgo` naam purane project
   ke paas hai), Production branch `main`, Framework preset: None,
   Build command: khaali, Root directory: `cloudflare-site/site`,
   Build output directory: `.`
4. Nayi URL par price/chart/label verify karo. Phir hi faisla: nayi URL rakho,
   ya purana project hata kar `tradealgo` naam Git project ko do (Himanshu ki haan par hi)
5. Uske baad har `main` push par site khud deploy hogi

**C. Wrangler (laptop se):**
```
npx wrangler login
npx wrangler pages deploy site --project-name tradealgo
```

## GitHub sync plan
- Website ka source of truth = GitHub repo (upar wala B option)
- Edit flow: file badlo → commit → push → Cloudflare auto-deploy (1–2 min)
- Paper record update: sirf `site/assets/data.js` badlo, push karo
- Python/Streamlit platform repo me hi rehta hai; ye website uska public face hai
- Merge/deploy hamesha Himanshu ki haan se

## UI — purani Streamlit website jaisa (21 Dec 2026)
Sidebar 260px brand card (logo + TEST·ANALYZE·IMPROVE + Guest pill), nav groups
Start Here / Trade Desk / Practice / Research / Automation / More / Advanced,
16px nav rows, upar bada logo wala header + PAPER ONLY strip, dark glass cards.
Sidebar toggle: khula ho toh andar top-right, band ho toh bahar top-left.
☰ Menu button, back-to-top aur theme toggle nahi hain (purani site ki tarah hataye hue).
Har page par checklist/table/FAQ wala bharpur content `site/assets/content.js` me hai.

## Pages (28)
Start: How It Works · How to Build · Trading Desk (real price + chart)
Tools: Position Size · Journal · Practice Room · Option Breakeven
Testing: Backtest (3 tabs) · Dynamic Options · Reality Check · Test Lab ·
Market Research · Strategy Builder (3-step) · AI Agent · Auto Tester · Scanner
Paper & Live: Paper Trading · Sandbox 🔒 · Upstox 🔒 · Alerts 🔒 · Live Markets
You: Profile · Feedback
Advanced: Tick Engine (labelled simulation) · Agent Lab · Swarm Lab · OpenAlgo 🔒 · Live Trading 🔒

Locked pages owner-login wale hain — public site par account data/order kabhi nahi.
