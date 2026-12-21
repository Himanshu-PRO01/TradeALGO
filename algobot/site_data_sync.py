"""Sync Cloudflare site paper numbers from the 90-day audit ledger.

Roz wala audit (run_90day_logger.py --once) ledger likhne ke baad ye
module cloudflare-site/site/assets/data.js ke paper numbers khud update
kar deta hai, taaki site par purane number na dikhen aur haath se update
na karna pade. Workflow usi commit me data.js bhi add karta hai, phir
Cloudflare auto-deploy site fresh kar deta hai.

Sirf ledger se sach me nikalne wale number badalte hain:
  net (cumulative), daysRecorded, bestDay/worstDay + labels,
  firstDay, lastRecorded.

trades / won / winPct ledger se NAHI badalte: ledger ka trade_count
sirf us din finalize hue trades ginata hai (Day 29 par kul 8), jabki
site par paper record ke kul 21 trades / 13 won hain. Ledger se
overwrite karne par site par galat girawat dikhegi, isliye wo teen
field jaise hain waise rehte hain jab tak unka bharosemand source
na mile. Baaki saare field (rules, capitalPlan, ...) bhi untouched.

Fake number kabhi nahi: ledger khaali/garab ho toh kuch nahi badalta.
"""
from __future__ import annotations

import csv
import datetime as dt
import re
from pathlib import Path

LEDGER_CSV = Path("audit_logs") / "90_day_audit_ledger.csv"
DATA_JS = Path("cloudflare-site") / "site" / "assets" / "data.js"


def _fmt_date(iso: str) -> str:
    """2026-12-21 -> '21 Dec 2026' (site ka existing format)."""
    return dt.date.fromisoformat(iso.strip()).strftime("%-d %b %Y")


def ledger_stats(ledger_path: Path = LEDGER_CSV) -> dict | None:
    """Ledger se site paper stats; ledger na ho/khaali ho toh None."""
    if not ledger_path.exists():
        return None
    with ledger_path.open(newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r.get("date")]
    if not rows:
        return None
    rows.sort(key=lambda r: r["date"])
    last = rows[-1]
    best = max(rows, key=lambda r: float(r["daily_net_pnl"]))
    worst = min(rows, key=lambda r: float(r["daily_net_pnl"]))
    return {
        "net": round(float(last["cumulative_net_pnl"])),
        "daysRecorded": int(last.get("day_index") or len(rows)),
        "bestDay": round(float(best["daily_net_pnl"])),
        "bestDayLabel": _fmt_date(best["date"]),
        "worstDay": round(float(worst["daily_net_pnl"])),
        "worstDayLabel": _fmt_date(worst["date"]),
        "firstDay": _fmt_date(rows[0]["date"]),
        "lastRecorded": _fmt_date(last["date"]),
    }


def _replace_field(text: str, field: str, value) -> str:
    """data.js me ek field ki value badlo, baaki sab (comments samet) same."""
    if isinstance(value, str):
        rendered = f'"{value}"'
        pattern = rf'({field}:\s*)"[^"]*"'
    else:
        rendered = str(value)
        pattern = rf"({field}:\s*)-?\d+(?:\.\d+)?"
    new_text, count = re.subn(pattern, rf"\g<1>{rendered}", text, count=1)
    if count == 0:
        raise ValueError(f"data.js me field nahi mila: {field}")
    return new_text


def sync_site_data(ledger_path: Path = LEDGER_CSV,
                   data_js_path: Path = DATA_JS) -> dict | None:
    """Ledger stats data.js me likho. Stats return karo, na ho toh None.

    File tabhi likhti hai jab kuch badla ho, taaki roz ka commit
    bina wajah bada na ho.
    """
    stats = ledger_stats(ledger_path)
    if stats is None or not data_js_path.exists():
        return None
    text = data_js_path.read_text(encoding="utf-8")
    new_text = text
    for field, value in stats.items():
        new_text = _replace_field(new_text, field, value)
    if new_text != text:
        data_js_path.write_text(new_text, encoding="utf-8")
    return stats
