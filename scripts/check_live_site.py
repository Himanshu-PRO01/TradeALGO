#!/usr/bin/env python3
"""Check the DEPLOYED TradeALGO site (Cloudflare Pages) like a visitor.

The site moved off Streamlit to Cloudflare Pages (2026-12-21) and the
Streamlit app was deleted, but this check still probed the old Streamlit
URL and its /_stcore/health endpoint -- so every run failed and GitHub
emailed a failure notice. Default target is now the live Cloudflare URL;
override with SITE_URL or an argument. No secret needed (site is public).
"""
from __future__ import annotations
import argparse, http.client, os, sys, time, urllib.request

DEFAULT_URL = "https://tradealgo-git.pages.dev"

def fetch(url):
    """GET with retries; tolerate a truncated chunked body if we got content."""
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "site-check",
                                                       "Accept-Encoding": "identity"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read(200000).decode("utf-8", "replace")
        except http.client.IncompleteRead as e:
            if e.partial:
                return 200, e.partial.decode("utf-8", "replace")
            last = e
        except Exception as e:  # noqa: BLE001 - report, retry
            last = e
        time.sleep(2 * (attempt + 1))
    raise last

def main():
    ap = argparse.ArgumentParser(description="Check the deployed TradeALGO site.")
    env_url = os.environ.get("SITE_URL") or ""
    if "streamlit.app" in env_url:  # stale secret from the deleted Streamlit app
        print(f"Ignoring stale SITE_URL ({env_url}); site lives on Cloudflare now.")
        env_url = ""
    ap.add_argument("url", nargs="?", default=env_url or DEFAULT_URL)
    args = ap.parse_args()
    base = args.url.rstrip("/")
    print(f"\nChecking {base}\n" + "-" * 60)
    results, started = [], time.time()
    try:
        status, body = fetch(base + "/")
        if status != 200:
            results.append(("FAIL", "Homepage responds", f"HTTP {status}"))
        else:
            results.append(("PASS", "Homepage responds", f"{time.time()-started:.1f}s"))
            for label, needle in (("Title is TradeALGO", "TradeALGO"),
                                  ("Paper-only honesty label", "Paper trading only")):
                ok = needle in body
                results.append(("PASS" if ok else "FAIL", label,
                                "found" if ok else f"'{needle}' missing"))
    except Exception as e:  # noqa: BLE001
        results.append(("FAIL", "Homepage responds", f"{type(e).__name__}: {e}"))
    for status, label, detail in results:
        print(f"[{'OK  ' if status == 'PASS' else 'FAIL'}] {label:<38} {detail}")
    failed = [r for r in results if r[0] == "FAIL"]
    print("-" * 60)
    print(f"{len(results)-len(failed)} passed, {len(failed)} failed")
    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main())
