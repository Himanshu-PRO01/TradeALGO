"""Auto-sync: audit ledger -> site data.js paper numbers.

Day 29 (21 Dec 2026) ke asli ledger numbers se test: site par
29/90 din, net -456, aur ledger rows se derived trades/won/winPct
aana chahiye. Fixture me sirf 2 trade rows hain (Day 15 loss,
Day 23 win), isliye derived 2 trades / 1 won / 50%. Asli ledger
me kul 8/5 hai; site ke purane haath-likhe 21/13 ka koi ledger
row nahi, isliye wo mismatch preview me saaf likha hai.
"""
from pathlib import Path

from algobot.site_data_sync import ledger_stats, sync_site_data

LEDGER = """day_index,date,strategy,symbol,starting_equity,ending_equity,daily_gross_pnl,daily_charges,daily_net_pnl,daily_return_pct,trade_count,win_count,win_rate_pct,cumulative_net_pnl,cumulative_return_pct,max_drawdown,audit_hash,logged_at_utc
1,2026-10-07,stock_pullback,Reliance,100000.00,100000.00,0.00,0.00,0.00,0.00,0,0,0.0,0.00,0.00,0.00,aaa,2026-10-07T11:35:51+00:00
15,2026-10-28,stock_pullback,Reliance,100000.00,99731.80,-508.15,95.73,-603.88,-0.60,1,0,0.0,-268.20,-0.27,0.00,bbb,2026-10-28T16:36:14+00:00
23,2026-11-11,stock_pullback,Reliance,100000.00,99757.50,569.17,95.67,473.50,0.47,1,1,100.0,-242.50,-0.24,0.00,ccc,2026-11-11T17:52:29+00:00
29,2026-12-21,stock_pullback,Reliance,100000.00,99544.32,0.00,0.00,0.00,0.00,0,0,0.0,-455.68,-0.46,0.00,ddd,2026-12-21T11:41:20+00:00
"""

DATA_JS = """window.TA_DATA = {
  paper: {
    net: -1133,
    daysRecorded: 28,
    daysTotal: 90,
    trades: 21,
    won: 13,
    winPct: 62,
    bestDay: 474,  bestDayLabel: "11 Nov 2026",
    worstDay: -604, worstDayLabel: "28 Oct 2026",
    firstDay: "7 Oct 2026",
    lastRecorded: "18 Dec 2026"
  },
  rules: { dailyMaxLoss: 300, dailyProfitLock: 250 },
  capitalPlan: 5000,
  strategiesInRepo: 11,
  candidatesTested: 1277,
  chargePerTrade: 61
};
"""


def _write(tmp_path: Path):
    ledger = tmp_path / "ledger.csv"
    ledger.write_text(LEDGER, encoding="utf-8")
    data_js = tmp_path / "data.js"
    data_js.write_text(DATA_JS, encoding="utf-8")
    return ledger, data_js


def test_day29_stats_from_ledger(tmp_path):
    ledger, _ = _write(tmp_path)
    stats = ledger_stats(ledger)
    assert stats["daysRecorded"] == 29
    assert stats["net"] == -456
    assert stats["bestDay"] == 474
    assert stats["bestDayLabel"] == "11 Nov 2026"
    assert stats["worstDay"] == -604
    assert stats["worstDayLabel"] == "28 Oct 2026"
    assert stats["firstDay"] == "7 Oct 2026"
    assert stats["lastRecorded"] == "21 Dec 2026"
    assert stats["trades"] == 2
    assert stats["won"] == 1
    assert stats["winPct"] == 50


def test_sync_updates_data_js_and_preserves_rest(tmp_path):
    ledger, data_js = _write(tmp_path)
    stats = sync_site_data(ledger, data_js)
    assert stats is not None
    text = data_js.read_text(encoding="utf-8")
    assert "net: -456" in text
    assert "daysRecorded: 29" in text
    assert 'lastRecorded: "21 Dec 2026"' in text
    # Derived counts ledger rows se: purane haath-likhe 21/13/62 hat-te hain.
    assert "trades: 2" in text
    assert "won: 1" in text
    assert "winPct: 50" in text
    # Baaki field untouched.
    assert "capitalPlan: 5000" in text
    assert "candidatesTested: 1277" in text
    assert "dailyMaxLoss: 300" in text


def test_sync_is_idempotent(tmp_path):
    ledger, data_js = _write(tmp_path)
    sync_site_data(ledger, data_js)
    first = data_js.read_text(encoding="utf-8")
    sync_site_data(ledger, data_js)
    assert data_js.read_text(encoding="utf-8") == first


def test_missing_or_empty_ledger_changes_nothing(tmp_path):
    data_js = tmp_path / "data.js"
    data_js.write_text(DATA_JS, encoding="utf-8")
    assert sync_site_data(tmp_path / "nope.csv", data_js) is None
    empty = tmp_path / "empty.csv"
    empty.write_text("day_index,date\n", encoding="utf-8")
    assert sync_site_data(empty, data_js) is None
    assert data_js.read_text(encoding="utf-8") == DATA_JS
