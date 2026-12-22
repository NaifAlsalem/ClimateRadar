#!/usr/bin/env python3
"""
Climate Radar — Weekly Digest

Writes a short briefing from the signal archive:
  * High and Medium signals that are new this week,
  * High and Medium signals from earlier weeks that were found again,
  * signals whose risk level changed since an earlier scan.

"New" means Climate Radar first found the article in this period. The article's
own publication date is always shown next to it and can be older.

Every line comes from a saved signal with its source and link. The script does
not write any analysis of its own.

Usage (from the repository root):
    python scripts/weekly_digest.py                      Digest of the last 7 days, as a web page
    python scripts/weekly_digest.py --scan               Run and save a new scan first (needs DEEPSEEK_API_KEY)
    python scripts/weekly_digest.py --days 14
    python scripts/weekly_digest.py --format markdown --output digest.md

The web page prints cleanly: open it and choose Print > Save as PDF.
Standard library only (Python 3.9+).

© 2026 Dr. Naif Alsalem. All rights reserved.
"""

import argparse
import sys
from contextlib import closing
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

import archive_signals as ar
import export_report as er

CHANGE_NOTE = ("DeepSeek can rate the same article differently from one scan to the next, so a changed level "
               "is a reason to read the article, not proof that something happened.")


def level(r):
    return r["risk"] if r["relevant"] else "Out of scope"


def build_digest(db, start, end):
    rows = ar.latest_assessments(db, start, end)
    scans = db.execute("SELECT * FROM scans WHERE scanned_at >= ? AND scanned_at <= ? ORDER BY scanned_at",
                       (ar.iso(start), ar.iso(end))).fetchall()
    if not scans:
        raise ar.ArchiveError(f"No scan was saved between {er.fmt_date(start)} and {er.fmt_date(end)}. "
                              "Run archive_signals.py, or add --scan.")
    top = [r for r in ar.sort_signals(rows) if r["risk"] in ("High", "Medium")]
    before = {r["id"]: r for r in ar.latest_assessments(db, end=start - timedelta(seconds=1), relevant_only=False)}
    changed = []
    for r in ar.sort_signals(ar.latest_assessments(db, start, end, relevant_only=False)):
        old, new = before.get(r["id"]), level(r)
        if old and level(old) != new:
            changed.append({**r, "old_level": level(old), "new_level": new})
    return {
        "start": start, "end": end, "scans": scans, "rows": rows, "changed": changed,
        "first_ever": not before,
        "sections": [(f"{kind} {lv} signals", [r for r in top if r["risk"] == lv and (r["id"] in before) == again])
                     for kind, again in (("New", False), ("Found again:", True)) for lv in ("High", "Medium")],
    }


def facts(d):
    """The coverage lines at the top of the digest."""
    c = {k: sum(r["risk"] == k for r in d["rows"]) for k in ar.RISKS}
    lines = [f"{len(d['rows'])} signals from {len(d['scans'])} scan(s): " + ", ".join(f"{k} {v}" for k, v in c.items()) + "."]
    if d["first_ever"]:
        lines.append("There are no earlier scans in the archive, so every signal counts as new in this digest.")
    weak = [s for s in d["scans"] if (s["searches_ok"] or 0) < (s["searches"] or 0) or (s["assessed"] or 0) < (s["found"] or 0)]
    if weak:
        lines.append(f"{len(weak)} scan(s) were incomplete (some searches did not answer or some articles were not "
                     "assessed), so signals may be missing.")
    return lines


def signal_lines(r):
    meta = f"{er.fmt_date(er.parse_date(r['published']))} · {r['source']} · {r['category']}"
    warn = " (Check: DeepSeek's supporting quote was not found in the source text.)" if r["evidence"] and not r["evidence_found"] else ""
    return meta, (r["reason"] or "No reason given by DeepSeek.") + warn


def to_text(d, md):
    period = f"{er.fmt_date(d['start'])} to {er.fmt_date(d['end'])}"
    h1, h2 = ("# ", "## ") if md else ("", "")
    out = [h1 + "Climate Radar: Weekly Digest", "CONFIDENTIAL · Science Department", "", period, "", *facts(d), ""]
    for name, rows in d["sections"]:
        out += [f"{h2}{name} ({len(rows)})", ""]
        for r in rows:
            meta, reason = signal_lines(r)
            out += [f"- **{r['title']}**  " if md else f"- {r['title']}", f"  {meta}" + ("  " if md else ""),
                    f"  {reason}" + ("  " if md else ""), f"  {r['link'] or 'no link'}", ""]
        if not rows:
            out += ["None.", ""]
    out += [f"{h2}Risk level changed ({len(d['changed'])})", ""]
    out += [f"- {r['title']}: {r['old_level']} to {r['new_level']}. {r['link'] or 'no link'}" for r in d["changed"]] or ["None."]
    out += ["", CHANGE_NOTE] if d["changed"] else []
    return "\n".join(out + ["", er.NOTE, ""])


CSS = """
body{font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;color:#191919;background:#fff;max-width:800px;margin:32px auto;padding:0 20px}
h1{font-size:26px;margin:0}h2{font-size:18px;margin:28px 0 8px;border-bottom:1px solid #c2c2c2;padding-bottom:4px}
.sub{color:#595959}.item{margin:0 0 14px;padding-left:12px;border-left:4px solid #c2c2c2;break-inside:avoid;overflow-wrap:anywhere}
.High{border-color:#dc3c3d}.Medium{border-color:#fbb315}.item b{display:block}.item p{margin:2px 0}
.level{font-weight:600}a{color:#1b64be}.note{margin-top:32px;font-size:13px;color:#595959}
"""


def to_html(d):
    e = escape
    def link(r):
        return f'<a href="{e(r["link"])}">Open article</a>' if r["link"] else "No link"
    out = ["<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width\">",
           f"<title>Climate Radar: Weekly Digest</title><style>{CSS}</style></head><body><h1>Climate Radar: Weekly Digest</h1>",
           "<p class=\"sub\">CONFIDENTIAL · Science Department<br>",
           f"{er.fmt_date(d['start'])} to {er.fmt_date(d['end'])}</p>", *(f"<p>{e(x)}</p>" for x in facts(d))]
    for name, rows in d["sections"]:
        out.append(f"<h2>{name} ({len(rows)})</h2>" + ("" if rows else "<p>None.</p>"))
        for r in rows:
            meta, reason = signal_lines(r)
            out.append(f'<div class="item {r["risk"]}"><b>{e(r["title"])}</b><p class="sub"><span class="level">{r["risk"]}</span> · '
                       f'{e(meta)}</p><p>{e(reason)}</p>{link(r)}</div>')
    out.append(f"<h2>Risk level changed ({len(d['changed'])})</h2>" + ("" if d["changed"] else "<p>None.</p>"))
    out += [f'<div class="item {r["risk"]}"><b>{e(r["title"])}</b><p>{e(r["old_level"])} to {e(r["new_level"])}</p>{link(r)}</div>'
            for r in d["changed"]]
    out += [f"<p>{e(CHANGE_NOTE)}</p>"] if d["changed"] else []
    return "\n".join(out + [f'<p class="note">{e(er.NOTE)}</p></body></html>'])


def main():
    p = argparse.ArgumentParser(description="Climate Radar weekly digest, from the signal archive")
    p.add_argument("--days", type=int, default=7, help="Days the digest covers (default 7)")
    p.add_argument("--scan", action="store_true", help="Run a live scan and save it before writing the digest")
    p.add_argument("--watch", action="append", default=[], help="With --scan: watchlist word (repeatable)")
    p.add_argument("--format", choices=["html", "markdown", "text"], default="html")
    p.add_argument("--output", help="File to write (default reports/digest-<date>)")
    p.add_argument("--db", default=str(ar.DEFAULT_DB), help="Archive file")
    ar.add_connection_options(p)
    args = p.parse_args()
    if args.days < 1:
        raise ar.ArchiveError("--days must be 1 or more.")

    if args.scan:
        scan = ar.live_scan(args.html, args.base, args.model, watch=args.watch)
        with closing(ar.connect(args.db)) as db:
            ar.save_scan(db, scan)
    end = datetime.now(timezone.utc)
    with closing(ar.connect(args.db, must_exist=True)) as db:
        d = build_digest(db, end - timedelta(days=args.days), end)
    text = to_html(d) if args.format == "html" else to_text(d, args.format == "markdown")
    ext = {"html": "html", "markdown": "md", "text": "txt"}[args.format]
    out = Path(args.output or ar.ROOT / "reports" / f"digest-{datetime.now():%Y-%m-%d}.{ext}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"Digest saved to {out}", file=sys.stderr)
    print("\n".join(facts(d)), file=sys.stderr)


if __name__ == "__main__":
    ar.run_main(main)
