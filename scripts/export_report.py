#!/usr/bin/env python3
"""
Climate Radar — Report Export Utility (V2.4)

Runs the same scan as ClimateRadar.html, from the command line:
  1. DeepSeek Search looks up articles for the search topics in ClimateRadar.html
     (plus one search per --watch word), for the last --days days.
  2. The DeepSeek AI model assesses every article against the risk criteria
     written into ClimateRadar.html (the same prompt the page uses).
  3. Only assessed, in-scope articles are written to the report.

There are no built-in or saved signals. Without a DeepSeek key the script
stops and produces nothing.

The API key is read from the DEEPSEEK_API_KEY environment variable and is
never written to disk. To use your proxy instead, pass --base <proxy URL>
and leave the key unset.

Usage:
    export DEEPSEEK_API_KEY=sk-...          (Windows: set DEEPSEEK_API_KEY=sk-...)
    python3 scripts/export_report.py
    python3 scripts/export_report.py --risk High
    python3 scripts/export_report.py --category Negotiation --days 14
    python3 scripts/export_report.py --watch CBAM --watch "phase-out"
    python3 scripts/export_report.py --format markdown --output brief.md
    python3 scripts/export_report.py --format json --output scan.json

Standard library only (Python 3.9+).

© 2026 Dr. Naif Alsalem. All rights reserved.
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

HTML_FILE = "ClimateRadar.html"
DEFAULT_BASE = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-flash"
RESULTS_PER_QUERY = 15
MAX_ASSESSED = 160
BATCH_SIZE = 20
RISK_ORDER = {"High": 0, "Medium": 1, "Low": 2, "Unrated": 3}
CATEGORIES = ["Narrative", "Policy", "Negotiation", "Finance", "Alliance", "Strategic"]


# ── Read the search topics and the AI criteria from ClimateRadar.html ──────
# Reading them from the page keeps one source of truth: if you change the
# searches or the criteria there, this script follows automatically.

def load_page_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()
    topics = [{"category": c, "query": q} for c, q in re.findall(r"\{cat:'([^']+)',q:'([^']+)'\}", html)]
    sys_m = re.search(r"const SYSTEM_PROMPT=`(.*?)`;", html, re.S)
    tri_m = re.search(r"const user=`(Classify each item.*?)Items:\n\$\{JSON\.stringify\(items\)\}`;", html, re.S)
    if not topics or not sys_m or not tri_m:
        raise ValueError(f"Could not read search topics or AI criteria from {path}.")
    return {"topics": topics, "system_prompt": sys_m.group(1), "triage_prompt": tri_m.group(1)}


# ── DeepSeek calls ──────────────────────────────────────────────────────────

class DeepSeek:
    def __init__(self, base: str, key: str, model: str):
        self.base = base.rstrip("/")
        if self.base.endswith("/v1"):
            self.base = self.base[:-3]
        self.key = key
        self.model = model
        self.searches = 0
        self.calls = 0
        self.tokens = 0

    def _post(self, path: str, body: dict, timeout: int) -> dict:
        headers = {"Content-Type": "application/json", "User-Agent": "ClimateRadar-Export/2.4"}
        if self.key:
            headers["Authorization"] = "Bearer " + self.key
        req = urllib.request.Request(self.base + path, data=json.dumps(body).encode(), headers=headers, method="POST")
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                msg = e.read().decode("utf-8", "replace")[:300]
                if e.code in (408, 429, 500, 502, 503) and attempt < 2:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise RuntimeError(f"DeepSeek error {e.code} on {path}: {msg}") from None
            except urllib.error.URLError as e:
                raise RuntimeError(f"Could not reach {self.base}{path}: {e.reason}") from None

    def search(self, query: str, count: int = RESULTS_PER_QUERY) -> list:
        data = self._post("/v1/tools/search", {"query": query, "count": count}, timeout=30)
        self.searches += 1
        return data.get("results") or []

    def chat_json(self, system: str, user: str, max_tokens: int = 4000) -> dict:
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0.1,
            "max_tokens": max_tokens,
            "thinking": {"type": "disabled"},
            "response_format": {"type": "json_object"},
            "stream": False,
        }
        data = self._post("/chat/completions", body, timeout=120)
        self.calls += 1
        self.tokens += (data.get("usage") or {}).get("total_tokens", 0)
        text = data["choices"][0]["message"]["content"].strip()
        text = re.sub(r"^```(?:json)?|```$", "", text).strip()
        return json.loads(text)


# ── Helpers ─────────────────────────────────────────────────────────────────

def norm_title(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", "", t.lower())).strip()[:70]

def norm_space(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[“”\"']", "", s.lower())).strip()

def parse_date(s):
    if not s:
        return None
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None

def safe_url(u: str) -> str:
    return u if isinstance(u, str) and re.match(r"^https?://", u) else ""


# ── Scan ────────────────────────────────────────────────────────────────────

def run_scan(ds: DeepSeek, cfg: dict, days: int, watch: list) -> dict:
    after = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
    queries = [(f"{t['category']}: {t['query']}", t["query"]) for t in cfg["topics"]]
    queries += [(f"Watchlist: {w}", f'"{w}" climate') for w in watch]

    print(f"  DeepSeek Search: {len(queries)} searches, last {days} days…", file=sys.stderr)
    def one(q):
        label, text = q
        try:
            return label, ds.search(f"{text} after:{after} lang:en"), None
        except RuntimeError as e:
            return label, [], str(e)
    with ThreadPoolExecutor(max_workers=3) as ex:
        results = list(ex.map(one, queries))
    failed = [(l, e) for l, _, e in results if e]
    if len(failed) == len(results):
        raise RuntimeError("DeepSeek Search did not answer, so nothing was produced. " + failed[0][1])

    seen_t, seen_u, articles = set(), set(), []
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    for label, items, _ in results:
        for it in items:
            title = re.sub(r"\s+", " ", str(it.get("title") or "")).strip()[:200]
            link = safe_url(it.get("url"))
            if len(title) < 6 or norm_title(title) in seen_t or (link and link in seen_u):
                continue
            date = parse_date(it.get("date"))
            if date and date < cutoff:
                continue
            seen_t.add(norm_title(title))
            if link:
                seen_u.add(link)
            summary = re.sub(r"\s+", " ", str(it.get("summary") or it.get("snippet") or "")).strip()[:800]
            articles.append({"id": str(len(articles) + 1), "title": title, "summary": summary or title,
                             "source": it.get("site_name") or urllib.parse.urlparse(link).hostname or "Unknown source",
                             "date": date, "link": link, "found_by": "DeepSeek Search: " + label})

    todo = articles[:MAX_ASSESSED]
    print(f"  {len(articles)} articles found. DeepSeek is assessing {len(todo)}…", file=sys.stderr)
    for i in range(0, len(todo), BATCH_SIZE):
        batch = todo[i:i + BATCH_SIZE]
        items = [{"id": a["id"], "source": a["source"], "date": a["date"].strftime("%Y-%m-%d") if a["date"] else "unknown",
                  "title": a["title"], "text": a["summary"][:600]} for a in batch]
        prompt = cfg["triage_prompt"] + "Items:\n" + json.dumps(items, ensure_ascii=False)
        try:
            out = ds.chat_json(cfg["system_prompt"], prompt)
        except (RuntimeError, ValueError, KeyError) as e:
            print(f"  Warning: one batch was not assessed ({e}). Those articles are left out.", file=sys.stderr)
            continue
        by_id = {a["id"]: a for a in batch}
        for x in out.get("items", []):
            a = by_id.get(str(x.get("id")))
            if not a:
                continue  # the model cannot add articles, only assess the ones it was given
            relevant = x.get("relevant") is not False
            risk = x.get("risk") if x.get("risk") in ("High", "Medium", "Low") else None
            evidence = str(x.get("evidence") or "")
            a["ai"] = {
                "relevant": relevant,
                "risk": (risk or "Unrated") if relevant else None,
                "category": x.get("category") if x.get("category") in CATEGORIES else "Other",
                "reason": str(x.get("reason") or ""),
                "evidence": evidence,
                "evidence_found": bool(evidence) and norm_space(evidence) in norm_space(a["title"] + " " + a["summary"]),
            }

    assessed = [a for a in articles if "ai" in a]
    return {
        "generated": datetime.now(timezone.utc),
        "days": days,
        "model": ds.model,
        "searches_ok": len(results) - len(failed),
        "searches": len(results),
        "found": len(articles),
        "assessed": len(assessed),
        "out_of_scope": sum(1 for a in assessed if not a["ai"]["relevant"]),
        "signals": [a for a in assessed if a["ai"]["relevant"]],
        # Kept so archive_signals.py and evaluate_ratings.py can check what DeepSeek left out.
        "excluded": [a for a in assessed if not a["ai"]["relevant"]],
    }


# ── Output ──────────────────────────────────────────────────────────────────

NOTE = ("Note: Risk levels follow fixed criteria written into Climate Radar's code. The DeepSeek AI module found "
        "these articles with DeepSeek Search and assessed each one against these criteria. Please check the original "
        "article before relying on a signal. For the full criteria, visit https://github.com/NaifAlsalem/ClimateRadar "
        "or contact Dr. Naif Alsalem.")

def fmt_date(d):
    return d.strftime("%d %b %Y") if d else "Date unknown"

def counts(signals):
    c = {k: 0 for k in RISK_ORDER}
    for s in signals:
        c[s["ai"]["risk"]] += 1
    return c

def format_text(scan, signals):
    c = counts(signals)
    lines = ["CLIMATE RADAR V2.4: INTEL REPORT", "CONFIDENTIAL · Science Department",
             f"Generated: {scan['generated'].astimezone().strftime('%d/%m/%Y, %H:%M')}", "=" * 64, NOTE, "=" * 64,
             f"Signals: {len(signals)}   High: {c['High']}   Medium: {c['Medium']}   Low: {c['Low']}   Unrated: {c['Unrated']}",
             "=" * 64, ""]
    for i, s in enumerate(signals, 1):
        ev = "" if not s["ai"]["evidence"] else (" (quote found in source text)" if s["ai"]["evidence_found"] else " (quote NOT found in source text)")
        lines += [f"{i}. [{s['ai']['risk'].upper()}] {s['title']}", f"   {fmt_date(s['date'])} · {s['source']} · {s['ai']['category']}",
                  f"   Flagged for: {s['ai']['reason'] or 'no reason given by DeepSeek'}{ev}", f"   Link: {s['link'] or 'none'}", ""]
    return "\n".join(lines)

def format_markdown(scan, signals):
    c = counts(signals)
    lines = ["# Climate Radar V2.4: Intel Report", "**CONFIDENTIAL** · Science Department  ",
             f"**Generated:** {scan['generated'].astimezone().strftime('%d/%m/%Y, %H:%M')}", "", f"> {NOTE}", "",
             "| Signals | High | Medium | Low | Unrated |", "|---|---|---|---|---|",
             f"| {len(signals)} | {c['High']} | {c['Medium']} | {c['Low']} | {c['Unrated']} |", ""]
    for i, s in enumerate(signals, 1):
        warn = "" if not s["ai"]["evidence"] or s["ai"]["evidence_found"] else " ⚠ quote not found in source text"
        link = f"[HERE]({s['link']})" if s["link"] else "none"
        lines += [f"### {i}. {s['title']}", f"**{s['ai']['risk']}** · {fmt_date(s['date'])} · {s['source']} · {s['ai']['category']}  ",
                  f"Flagged for: {s['ai']['reason'] or 'no reason given by DeepSeek'}{warn}  ", f"Link: {link}", ""]
    return "\n".join(lines)

def format_json(scan, signals):
    def ser(s):
        return {**{k: v for k, v in s.items() if k != "date"}, "date": s["date"].isoformat() if s["date"] else None}
    meta = {k: v for k, v in scan.items() if k not in ("signals", "excluded", "generated")}
    return json.dumps({"generated": scan["generated"].isoformat(), **meta, "note": NOTE, "signals": [ser(s) for s in signals],
                       "excluded": [ser(s) for s in scan.get("excluded", [])]},
                      ensure_ascii=False, indent=2)


def main():
    p = argparse.ArgumentParser(description="Climate Radar report export (DeepSeek Search + DeepSeek assessment)")
    p.add_argument("--risk", choices=["High", "Medium", "Low"], help="Only this risk level")
    p.add_argument("--category", choices=CATEGORIES + ["Other"], help="Only this category")
    p.add_argument("--days", type=int, default=30, help="Search period in days (default 30)")
    p.add_argument("--watch", action="append", default=[], help="Watchlist word; adds one search (repeatable)")
    p.add_argument("--format", choices=["text", "markdown", "json"], default="text")
    p.add_argument("--output", help="Write the report to this file instead of the screen")
    p.add_argument("--html", default=HTML_FILE, help=f"Path to the page (default {HTML_FILE})")
    p.add_argument("--base", default=os.environ.get("DEEPSEEK_BASE", DEFAULT_BASE), help="DeepSeek endpoint or your proxy URL")
    p.add_argument("--model", default=DEFAULT_MODEL, choices=["deepseek-flash", "deepseek-v4-pro"])
    args = p.parse_args()

    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not key and "api.deepseek.com" in args.base:
        print("DeepSeek is not set up: set the DEEPSEEK_API_KEY environment variable, or pass --base with your proxy URL.\n"
              "Nothing was produced. Climate Radar has no built-in or saved findings.", file=sys.stderr)
        sys.exit(2)
    try:
        cfg = load_page_config(args.html)
    except (OSError, ValueError) as e:
        print(f"ERROR: {e} Run from the repository root.", file=sys.stderr)
        sys.exit(1)

    print("\n◈ CLIMATE RADAR — Report Export", file=sys.stderr)
    ds = DeepSeek(args.base, key, args.model)
    try:
        scan = run_scan(ds, cfg, args.days, args.watch)
    except RuntimeError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)

    signals = [s for s in scan["signals"]
               if (not args.risk or s["ai"]["risk"] == args.risk) and (not args.category or s["ai"]["category"] == args.category)]
    signals.sort(key=lambda s: (RISK_ORDER[s["ai"]["risk"]], -(s["date"].timestamp() if s["date"] else 0)))
    report = {"text": format_text, "markdown": format_markdown, "json": format_json}[args.format](scan, signals)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"  Report saved to: {args.output}", file=sys.stderr)
    else:
        print(report)
    print(f"  {scan['searches_ok']}/{scan['searches']} searches answered, {scan['found']} articles found, {scan['assessed']} assessed, "
          f"{scan['out_of_scope']} out of scope, {len(signals)} in the report. DeepSeek use: {ds.searches} searches, "
          f"{ds.calls} AI calls, {ds.tokens:,} tokens.", file=sys.stderr)


if __name__ == "__main__":
    main()
