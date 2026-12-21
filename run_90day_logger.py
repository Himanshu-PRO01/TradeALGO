#!/usr/bin/env python3
"""TradeALGO 90-Day Paper Trading & SEBI Track Record CLI Runner.

Usage:
  # Run in 24/7 autonomous daemon mode (sleeps outside market hours, wakes up on open):
  python run_90day_logger.py --daemon

  # Run a single immediate evaluation check right now:
  python run_90day_logger.py --once

  # Check current 90-day track record status and ledger:
  python run_90day_logger.py --status
"""
from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

from algobot.paper_trading_daemon import (
    AUDIT_DIR,
    LEDGER_CSV,
    TRADES_CSV,
    AuditLedger,
    PaperTradingDaemon,
    get_market_session_status,
)


if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def print_status(config_path: str, symbol: str) -> None:
    ledger = AuditLedger(LEDGER_CSV)
    days_done = ledger.get_days_logged()
    session = get_market_session_status()

    print("\n" + "=" * 76)
    print(" [STATUS] TRADEALGO 90-DAY AUDIT TRACK RECORD STATUS")
    print("=" * 76)
    print(f" Strategy Config:   {config_path}")
    print(f" Target Market:     {symbol}")
    print(f" Progress:          {days_done} / 90 Market Days Completed ({(days_done/90)*100:.1f}%)")
    print(f" Market Session:    {'[OPEN] (09:15-15:30 IST)' if session.is_open else '[CLOSED]'}")
    print(f" Current IST Time:  {session.now_ist.strftime('%Y-%m-%d %H:%M:%S IST')}")
    print(f" Master Ledger:     {LEDGER_CSV}")
    print(f" Trade Audit CSV:   {TRADES_CSV}")

    last = ledger.get_last_entry()
    if last:
        print("\n--- LATEST RECORDED TRADING DAY ---")
        print(f" Date:              {last.get('date')}")
        print(f" Starting Capital:  Rs. {float(last.get('starting_equity', 0)):,.2f}")
        print(f" Ending Equity:     Rs. {float(last.get('ending_equity', 0)):,.2f}")
        print(f" Daily Net P&L:     Rs. {float(last.get('daily_net_pnl', 0)):>+,.2f}")
        print(f" Cumulative P&L:    Rs. {float(last.get('cumulative_net_pnl', 0)):>+,.2f}")
        print(f" Cumulative Return: {float(last.get('cumulative_return_pct', 0)):>+.2f}%")
        print(f" Trades / Wins:     {last.get('trade_count')} / {last.get('win_count')}")
        print(f" SHA-256 Hash:      {str(last.get('audit_hash'))[:24]}...")
    else:
        print("\n * No daily closing rows finalized yet. Start the daemon to record Day 1.")
    print("=" * 76 + "\n")



def run_nifty_daily_paper() -> None:
    """NIFTY Rs10k defined-risk strategy ka aaj ka paper run record karo.

    Daily audit workflow ke saath chalta hai: real (delayed) NIFTY prices,
    fake money, Rs 300 daily loss cap strategy ke andar hai. Result
    audit_logs/nifty_paper_record.csv me ek row per trading day jata hai,
    jo Paper Trading page ke 90-Day Paper Record section me dikhta hai.
    Koi broker/Groww order nahi -- paper only. Fail ho toh audit rukta nahi.
    """
    import csv
    from pathlib import Path

    try:
        from algobot.live_data import fetch_ohlc
        from algobot.nifty_spread import load_spread_config, paper_run

        cfg = load_spread_config("configs/nifty_10k_defined_risk.yaml")
        df = fetch_ohlc("^NSEI", "5m", "5d")
        if df is None or df.empty:
            print("[NIFTY PAPER] No data, skipping today.")
            return
        last_day = df.index.normalize().max()
        day_df = df[df.index.normalize() == last_day]
        result = paper_run(day_df, cfg)
        summary = result["summary"]
        date_str = str(last_day.date())
        net = float(summary.get("net_pnl", 0.0))

        out = Path("audit_logs") / "nifty_paper_record.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        rows = []
        if out.exists():
            with out.open(newline="", encoding="utf-8") as fh:
                rows = [r for r in csv.DictReader(fh) if r.get("date") != date_str]
        cumulative = sum(float(r.get("net_pnl") or 0) for r in rows) + net
        rows.append({
            "date": date_str,
            "strategy": "nifty_10k_defined_risk",
            "trades": summary.get("trades", 0),
            "net_pnl": round(net, 2),
            "cumulative_net_pnl": round(cumulative, 2),
            "daily_loss_cap": cfg.max_daily_loss_rupees,
            "source": "Yahoo ^NSEI 5m delayed, BS-model option prices, paper only",
        })
        rows.sort(key=lambda r: r["date"])
        with out.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"[NIFTY PAPER] {date_str}: trades={summary.get('trades', 0)} "
              f"net=Rs {net:.0f} cumulative=Rs {cumulative:.0f} (cap Rs {cfg.max_daily_loss_rupees:.0f}/day)")
        # Expiry-week challenger (candidate #142, +Rs 915 on only 4
        # walk-forward trades = luck-sized, not evidence): paper-only
        # forward record at Rs 10,000 scale, same Rs 300 daily cap,
        # 1 trade/day, never expiry day. Fail-soft like the rest.
        try:
            from algobot.expiry_week_paper import record_expiry_week_day

            ew = record_expiry_week_day(df)
            print(f"[EXPIRY-WEEK PAPER] {ew['date']}: trades={ew['trades']} "
                  f"net=Rs {ew['net_pnl']:.0f} cumulative=Rs {ew['cumulative_net_pnl']:.0f} "
                  f"(paper only, no proven edge)")
        except Exception as exc:
            print(f"[EXPIRY-WEEK PAPER] skipped: {exc}")
        # HF paper mode: up to 100 trades/day, Rs 300 cap sakht,
        # charges alag gin kar record. 1-minute bars chahiye warna
        # 5m par din me 75 bar hi hote hain, 100 trades namumkin.
        try:
            from algobot.expiry_week_paper import record_hf_day

            hf_df = fetch_ohlc("^NSEI", "1m", "5d")
            hf = record_hf_day(hf_df)
            print(f"[HF PAPER] {hf['date']}: trades={hf['trades']}/{hf['max_trades']} "
                  f"gross=Rs {hf['gross_pnl']:.0f} charges=Rs {hf['charges']:.0f} "
                  f"net=Rs {hf['net_pnl']:.0f} cap_hit={hf['cap_hit']} "
                  f"({hf['stopped_reason']}, paper only)")
        except Exception as exc:
            print(f"[HF PAPER] skipped: {exc}")
        # Rs 5,000 scale expiry-week paper (CAPITAL_5000_PLAN.md):
        # daily cap Rs 100 (2%), debit cap Rs 69/share kyunki Monday
        # ATM lot aam taur par Rs 5,000 se bada hai. Paper only,
        # live gates band hain. Fail-soft like the rest.
        try:
            from algobot.capital_5k import record_5k_day

            five = record_5k_day(df)
            print(f"[5K PAPER] {five['date']}: trades={five['trades']} "
                  f"net=Rs {five['net_pnl']:.0f} "
                  f"cumulative=Rs {five['cumulative_net_pnl']:.0f} "
                  f"(cap Rs {five['daily_loss_cap']:.0f}/day, paper only)")
        except Exception as exc:
            print(f"[5K PAPER] skipped: {exc}")
    except Exception as exc:  # audit cycle kabhi is wajah se fail na ho
        print(f"[NIFTY PAPER] skipped: {exc}")
    # Training data store: real bars + option-chain snapshot roz record
    # karo (Yahoo 60 din se purana 5m data nahi deta, premium history
    # kahin free nahi milti). Fail-soft: audit cycle rukna nahi chahiye.
    try:
        from algobot.data_store import (fetch_and_record_option_chain,
                                        fetch_and_store_bars)
        info = fetch_and_store_bars()
        print(f"[DATA STORE] bars +{info['bars_added']} "
              f"({info['days']} days stored)")
        chain = fetch_and_record_option_chain()
        print(f"[DATA STORE] option chain +{chain['rows_added']} rows "
              f"(expiry {chain['expiry']})")
    except Exception as exc:
        print(f"[DATA STORE] skipped: {exc}")

def sync_site_numbers() -> None:
    """Site ke paper numbers ledger se auto-update karo (fail-soft).

    cloudflare-site/site/assets/data.js badalta hai; workflow usi
    commit me use add karta hai, Cloudflare auto-deploy site fresh
    kar deta hai. Fail ho toh audit rukta nahi.
    """
    try:
        from algobot.site_data_sync import sync_site_data

        stats = sync_site_data()
        if stats:
            print(f"[SITE SYNC] data.js updated: {stats['daysRecorded']}/90 days, "
                  f"net Rs {stats['net']}, last {stats['lastRecorded']}")
        else:
            print("[SITE SYNC] ledger/data.js nahi mila, skip.")
    except Exception as exc:
        print(f"[SITE SYNC] skipped: {exc}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="TradeALGO 90-Day SEBI-Compliant Paper Trading Logger & 24/7 Daemon"
    )
    parser.add_argument(
        "--config",
        default="configs/stock_pullback.yaml",
        help="Path to strategy config YAML (default: configs/stock_pullback.yaml)",
    )
    parser.add_argument(
        "--symbol",
        default="Reliance",
        help="Display market symbol (default: Reliance)",
    )
    parser.add_argument(
        "--ticker",
        default="RELIANCE.NS",
        help="Market data ticker (default: RELIANCE.NS)",
    )
    parser.add_argument(
        "--interval",
        default="5m",
        help="Candle timeframe interval (default: 5m)",
    )
    parser.add_argument(
        "--period",
        default="1mo",
        help="Historical lookback window (default: 1mo)",
    )
    parser.add_argument(
        "--poll",
        type=int,
        default=60,
        help="Seconds between evaluation ticks during market hours (default: 60)",
    )
    parser.add_argument(
        "--target-days",
        type=int,
        default=90,
        help="Target trading days for compliance certification (default: 90)",
    )
    parser.add_argument(
        "--multi-asset",
        action="store_true",
        help="Monitor winning bluechip portfolio (Reliance, HDFC Bank, ICICI Bank, Nifty 50)",
    )
    parser.add_argument(
        "--daemon",
        action="store_true",
        help="Run continuously 24/7 (sleeps outside market hours, wakes up on open)",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run a single evaluation pass immediately and exit",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Show current 90-day track record status and exit",
    )

    args = parser.parse_args()

    if args.status:
        print_status(args.config, args.symbol)
        return

    portfolio_assets = None
    if args.multi_asset:
        portfolio_assets = [
            {"symbol": "Reliance", "ticker": "RELIANCE.NS", "qty": 50},
            {"symbol": "HDFC Bank", "ticker": "HDFCBANK.NS", "qty": 100},
            {"symbol": "ICICI Bank", "ticker": "ICICIBANK.NS", "qty": 100},
            {"symbol": "Maruti Suzuki", "ticker": "MARUTI.NS", "qty": 10},
            {"symbol": "M&M", "ticker": "M&M.NS", "qty": 40},
        ]

    daemon = PaperTradingDaemon(
        config_path=args.config,
        symbol=args.symbol,
        ticker=args.ticker,
        interval=args.interval,
        period=args.period,
        poll_interval_seconds=args.poll,
        target_days=args.target_days,
        assets=portfolio_assets,
    )

    if args.once:
        print(f"\n[MANUAL TICK] Evaluating {args.symbol} ({args.ticker}) with {args.config}...")
        account, open_snapshot, summary, status_info = daemon.evaluate_market_tick()
        daemon.print_terminal_banner(account, open_snapshot, summary, status_info)
        session = get_market_session_status()
        if session.now_ist.time() >= dt.time(15, 30) and not session.is_weekend:
            daemon.check_and_finalize_daily_close(session.now_ist)
        daemon.export_trade_audit_csv()
        run_nifty_daily_paper()
        sync_site_numbers()
        return

    # Default or --daemon: continuous 24/7 loop
    daemon.run_continuous_loop()


if __name__ == "__main__":
    main()
