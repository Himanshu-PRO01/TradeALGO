/* ============================================================
   TradeALGO — EDIT YOUR NUMBERS HERE (only this file)
   Paper record ke number yahan badlo, poori site par badal jayenge.
   Source: TradeALGO audit ledger. Fake number kabhi mat likho.
   ============================================================ */
window.TA_DATA = {
  paper: {
    net: -898,           // total net ₹ (after charges), cumulative -455.68
    daysRecorded: 37,    // 90-day record me kitne din hue (21 Dec: 0 naye trades)
    daysTotal: 90,
    trades: 11,
    won: 6,
    winPct: 55,
    bestDay: 474,  bestDayLabel: "11 Nov 2026",
    worstDay: -609, worstDayLabel: "30 Dec 2026",
    firstDay: "7 Oct 2026",
    lastRecorded: "1 Jan 2027"
  },
  rules: { dailyMaxLoss: 300, dailyProfitLock: 250 },
  capitalPlan: 5000,
  strategiesInRepo: 11,
  candidatesTested: 1277,   // curated strategy candidates in the repo record — the headline number
  variantsTested: 1512000,  // approx parameter variants swept by the half-hourly simulator (run116, 27 Dec 2026) — variants, NOT distinct strategies; never market this as "15 lakh strategies"
  variantsAsOf: "27 Dec 2026",
  chargePerTrade: 61   // approx round-trip charges ₹, page par label ke saath dikhta hai
};
