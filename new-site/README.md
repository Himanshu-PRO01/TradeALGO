# TradeALGO — New Website v2

Premium redesign of the TradeALGO landing site, built 2026-12-27.
Lives under `new-site/` so the existing production site is untouched.
Merge to main only on Boss's explicit yes.

## What's inside
- `index.html` — single self-contained page (inline CSS/JS, no dependencies)
  - 6 design tips: visual hierarchy, 8-point grid, 4-size type scale,
    full-bleed hero, layered glass, ambient light
  - Running candlestick chart with travelling marker (illustrative, not live)
  - Right-side Paper Signals panel + rotating BUY/SELL/WAIT wheel
  - "AI se strategy banao" animation (steps tick, then result card)
  - Interactive Strategy Validator demo (illustrative, not a prediction)
  - AI Coach chat panel (calls POST /api/ai)
  - Pricing Free ₹0 vs Pro ₹199/mo planned, FAQ, disclaimer
- `functions/api/ai.js` — Cloudflare Pages Function for AI Coach.
  Calls Inferway (OpenAI-compatible). Key only from Cloudflare secret
  `INFERWAY_API_KEY` — never in code. Without secret, coach shows demo mode.

## Honest rules (unchanged)
PAPER ONLY / Live orders OFF. Delayed/illustrative data labelled.
1,277 strategy candidates tested, 0 passed. No profit guarantee,
no personalised advice, safety tools never paywalled.

## Deploy (later, on Boss's yes)
Upload this folder to Cloudflare Pages, add secret `INFERWAY_API_KEY`.
