#!/usr/bin/env python3
"""
Climate Radar — Link Validator (V2.4)

Checks that links still work:
  * the source page and PDF links in the Decisions library (UNFCCC decisions
    and IPCC reports) inside ClimateRadar.html, and
  * optionally, the article links in a report made with
    `scripts/export_report.py --format json` (use --report).

Usage:
    python3 scripts/validate_links.py
    python3 scripts/validate_links.py --verbose
    python3 scripts/validate_links.py --output report.txt
    python3 scripts/validate_links.py --report scan.json

Exit code 1 if any link is broken, so it can run in GitHub Actions.
Standard library only (Python 3.9+).

© 2026 Dr. Naif Alsalem. All rights reserved.
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

# ── Configuration ────────────────────────────────────────────
TIMEOUT = 15
MAX_WORKERS = 5
HTML_FILE = "ClimateRadar.html"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ClimateRadar-LinkValidator/2.4)",
    "Accept": "text/html,application/pdf,*/*",
}


def extract_library_links(filepath: str) -> list[dict]:
    """Extract the source and PDF links of every Decisions library entry."""
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    results = []
    # Each entry looks like {id:'u1',body:'UNFCCC',…,title:'…',…,link:'https://…',pdf:'https://…',…}
    for m in re.finditer(r"\{id:'([ui]\d+)',body:'([^']+)'(.*?)\}", content):
        entry_id, body, rest = m.group(1), m.group(2), m.group(3)
        title = re.search(r"title:'((?:[^'\\]|\\.)*)'", rest)
        title = title.group(1) if title else "Unknown"
        for kind in ("link", "pdf"):
            u = re.search(kind + r":'(https?://[^']+)'", rest)
            if u:
                results.append({"id": f"{entry_id}-{kind}", "url": u.group(1),
                                "label": f"{body} · {title} ({'PDF' if kind == 'pdf' else 'source page'})"})
    return results


def extract_report_links(filepath: str) -> list[dict]:
    """Extract article links from a JSON report made by export_report.py."""
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [{"id": f"signal-{i}", "url": s["link"], "label": f"Signal {i}: {s.get('title', '')[:70]}"}
            for i, s in enumerate(data.get("signals", []), 1) if s.get("link")]


def check_url(item: dict) -> dict:
    """Check that a URL answers. Tries HEAD first, then GET, because many sites refuse HEAD."""
    url = item["url"]
    last = None
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, headers=HEADERS, method=method)
        try:
            start = time.time()
            with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
                elapsed = round((time.time() - start) * 1000)
                return {**item, "status": "OK", "code": response.status, "ms": elapsed}
        except urllib.error.HTTPError as e:
            last = {**item, "status": "HTTP_ERROR", "code": e.code, "ms": 0}
            if e.code not in (403, 405, 429, 501):
                return last
        except urllib.error.URLError as e:
            last = {**item, "status": "UNREACHABLE", "code": 0, "ms": 0, "reason": str(e.reason)}
        except Exception as e:
            last = {**item, "status": "ERROR", "code": 0, "ms": 0, "reason": str(e)}
    # 403 / 429 on both tries usually means the site blocks scripts, not that the link is dead.
    if last and last["code"] in (403, 429):
        last["status"] = "BLOCKED"
    return last


def main():
    parser = argparse.ArgumentParser(description="Climate Radar Link Validator")
    parser.add_argument("--verbose", action="store_true", help="Show all results including OK")
    parser.add_argument("--output", type=str, help="Write report to file")
    parser.add_argument("--html", default=HTML_FILE, help=f"Path to the page (default {HTML_FILE})")
    parser.add_argument("--report", help="Also check the article links in a JSON report from export_report.py")
    args = parser.parse_args()

    print("\n◈ CLIMATE RADAR — Link Validator")
    print(f"  Run time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Source:   {args.html}" + (f" + {args.report}" if args.report else "") + "\n")

    try:
        links = extract_library_links(args.html)
        if args.report:
            links += extract_report_links(args.report)
    except FileNotFoundError as e:
        print(f"  ERROR: {e.filename} not found. Run from repo root.")
        sys.exit(1)

    print(f"  Found {len(links)} URLs. Checking...\n")

    results = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [executor.submit(check_url, item) for item in links]
        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            symbol = "✓" if result["status"] == "OK" else ("?" if result["status"] == "BLOCKED" else "✗")
            if args.verbose or result["status"] != "OK":
                print(f"  {symbol} [{result['status']:12}] {result['url'][:65]}")

    ok = [r for r in results if r["status"] == "OK"]
    blocked = [r for r in results if r["status"] == "BLOCKED"]
    broken = [r for r in results if r["status"] not in ("OK", "BLOCKED")]

    report_lines = [
        "\n" + "─" * 60,
        f"  SUMMARY: {len(ok)}/{len(results)} links OK",
        f"  Broken:  {len(broken)}",
        f"  Blocked: {len(blocked)} (the site refuses scripts; check these in a browser)",
        "─" * 60,
    ]
    for title, group in (("BROKEN LINKS", broken), ("BLOCKED (check by hand)", blocked)):
        if group:
            report_lines.append(f"\n  {title}:")
            for r in sorted(group, key=lambda x: x["id"]):
                report_lines.append(f"  • [{r['code']}] {r['label']}")
                report_lines.append(f"    {r['url']}")

    report = "\n".join(report_lines)
    print(report)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write("Climate Radar Link Validation Report\n")
            f.write(f"Generated: {datetime.now().isoformat()}\n")
            f.write(report)
        print(f"\n  Report saved to: {args.output}")

    sys.exit(1 if broken else 0)


if __name__ == "__main__":
    main()
