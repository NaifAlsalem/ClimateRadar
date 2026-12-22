#!/usr/bin/env python3
"""
Climate Radar — Trend Analysis

Shows how often each theme (CBAM, phase-out, loss and damage and the others
listed in ClimateRadar.html) appears in the archive week by week, and whether a
larger share of its signals is being rated High.

How it counts:
  * Each signal counts once, in the week it was PUBLISHED. Signals with no date
    are left out of the charts and their number is shown.
  * Charts show the SHARE of that week's signals that mention a theme, not the
    raw number, because weeks with more scans naturally find more articles.
  * Signals found only by a watchlist search are left out by default. Otherwise
    adding a watchlist word would look like a rising trend.
  * "Rising" and "Falling" are used only when the last 4 full weeks differ from
    the 4 before by more than chance would explain (Fisher's exact test, 5% level).

The archive needs about 8 weeks of scans before it can show a direction.

Usage (from the repository root):
    python scripts/trend_analysis.py
    python scripts/trend_analysis.py --weeks 26
    python scripts/trend_analysis.py --csv trends.csv

Standard library only (Python 3.9+).

© 2026 Dr. Naif Alsalem. All rights reserved.
"""

import argparse
import csv
import re
import sys
from contextlib import closing
from datetime import datetime, timedelta, timezone
from html import escape
from math import comb
from pathlib import Path

import archive_signals as ar
import export_report as er

SPAN = 4        # weeks in each half of the comparison
MIN_SIGNALS = 8  # signals needed in each half before a direction is given


def load_themes(path):
    """Read the theme list from ClimateRadar.html, so page and script use the same one."""
    html = Path(path).read_text(encoding="utf-8")
    block = re.search(r"const THEMES=\[(.*?)\n\];", html, re.S)
    found = re.findall(r"\{label:'([^']+)',keys:\[([^\]]*)\]\}", block.group(1)) if block else []
    if not found:
        raise ar.ArchiveError(f"Could not read the theme list from {path}.")
    return {label: re.compile(r"(?<![a-z0-9])(?:" + "|".join(re.escape(k) for k in re.findall(r"'([^']+)'", keys)) + r")(?![a-z0-9])", re.I)
            for label, keys in found}


def monday(d):
    return d - timedelta(days=d.weekday())


def covered_days(db):
    """Every day that falls inside the search period of at least one scan."""
    days = set()
    for s in db.execute("SELECT scanned_at, days FROM scans"):
        end = er.parse_date(s["scanned_at"]).date()
        days |= {end - timedelta(days=n) for n in range(s["days"] or 0)}
    return days


def fisher(a, n1, b, n2):
    """Two-sided p-value for a/n1 against b/n2."""
    k, n = a + b, n1 + n2
    def prob(x):
        return comb(n1, x) * comb(n2, k - x) / comb(n, k)
    here = prob(a)
    return sum(p for x in range(max(0, k - n2), min(k, n1) + 1) if (p := prob(x)) <= here * (1 + 1e-9))


def direction(new, new_n, old, old_n):
    if min(new_n, old_n) < MIN_SIGNALS:
        return "Too few signals to say"
    if fisher(new, new_n, old, old_n) >= 0.05:
        return "No clear change"
    return "Rising" if new / new_n > old / old_n else "Falling"


def analyse(db, themes, weeks, include_watchlist, today):
    rows = ar.latest_assessments(db)
    if not rows:
        raise ar.ArchiveError("The archive has no signals yet.")
    left_out = 0
    if not include_watchlist:
        topic = {r[0] for r in db.execute("SELECT DISTINCT article_id FROM assessments WHERE found_by NOT LIKE '%Watchlist:%' OR found_by IS NULL")}
        left_out = sum(r["id"] not in topic for r in rows)
        rows = [r for r in rows if r["id"] in topic]
    for r in rows:
        d = er.parse_date(r["published"])
        r["week"] = monday(d.date()) if d else None
        text = f"{r['title']} {r['summary']}"
        r["themes"] = {t for t, rx in themes.items() if rx.search(text)}
    undated = sum(r["week"] is None for r in rows)
    covered = covered_days(db)
    this_week = monday(today)
    first = max(monday(min(covered)), this_week - timedelta(weeks=weeks - 1))
    table = []
    week = first
    while week <= this_week:
        inside = [r for r in rows if r["week"] == week]
        table.append({"week": week, "n": len(inside), "high": sum(r["risk"] == "High" for r in inside),
                      "full": week < this_week and all(week + timedelta(days=n) in covered for n in range(7)),
                      "counts": {t: sum(t in r["themes"] for r in inside) for t in themes},
                      "high_counts": {t: sum(t in r["themes"] and r["risk"] == "High" for r in inside) for t in themes}})
        week += timedelta(weeks=1)

    full = [w for w in table if w["full"]]
    recent, before = full[-SPAN:], full[-2 * SPAN:-SPAN]
    enough = len(before) == SPAN
    def total(ws, key, t=None):
        return sum(w[key][t] if t else w[key] for w in ws)
    summary = []
    for t in themes:
        a, b = total(recent, "counts", t), total(before, "counts", t)
        ha, hb = total(recent, "high_counts", t), total(before, "high_counts", t)
        summary.append({"theme": t, "recent": a, "recent_n": total(recent, "n"), "before": b, "before_n": total(before, "n"),
                        "high_recent": ha, "high_before": hb,
                        "mentions": direction(a, total(recent, "n"), b, total(before, "n")) if enough else "Needs more weeks",
                        "risk": direction(ha, a, hb, b) if enough else "Needs more weeks"})
    return {"table": table, "summary": summary, "undated": undated, "left_out": left_out, "full": len(full), "enough": enough}


# ── Output ──────────────────────────────────────────────────────────────────

def share(k, n):
    return f"{100 * k / n:.0f}% ({k} of {n})" if n else "no signals"


def chart(theme, table, top):
    """One small line chart: share of each week's signals that mention the theme."""
    W, H, L, R, T, B = 340, 150, 40, 14, 12, 26
    n = len(table)
    x = lambda i: L + (W - L - R) * (i / (n - 1) if n > 1 else 0.5)
    y = lambda v: T + (H - T - B) * (1 - v / top)
    svg = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{escape(theme)}: share of signals per week. The table below has the numbers.">']
    for v in (0, top / 2, top):
        svg.append(f'<line class="{"axis" if v == 0 else "grid"}" x1="{L}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>'
                   f'<text x="{L - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{100 * v:.0f}%</text>')
    points = [(i, w["counts"][theme] / w["n"] if w["n"] else None, w) for i, w in enumerate(table)]
    for (i, a, w1), (j, b, w2) in zip(points, points[1:]):
        if a is not None and b is not None:
            cls = "line" if w1["full"] and w2["full"] else "line part"
            svg.append(f'<line class="{cls}" x1="{x(i):.1f}" y1="{y(a):.1f}" x2="{x(j):.1f}" y2="{y(b):.1f}"/>')
    step = (W - L - R) / max(1, n - 1)
    for i, v, w in points:
        tip = f"Week of {w['week']:%d %b %Y}: {share(w['counts'][theme], w['n'])}" + ("" if w["full"] else ", incomplete week")
        if v is not None:
            svg.append(f'<circle class="{"dot" if w["full"] else "dot part"}" cx="{x(i):.1f}" cy="{y(v):.1f}" r="4"/>')
        svg.append(f'<rect class="hit" x="{x(i) - step / 2:.1f}" y="0" width="{step:.1f}" height="{H}" data-tip="{escape(tip)}"/>')
    for i in {0, n - 1}:
        anchor = "middle" if n == 1 else "start" if i == 0 else "end"
        svg.append(f'<text x="{x(i):.1f}" y="{H - 6}" text-anchor="{anchor}">{table[i]["week"]:%d %b}</text>')
    return "".join(svg) + "</svg>"


CSS = """
:root{color-scheme:light;--bg:#fff;--ink:#191919;--sub:#595959;--grid:#e7e7e7;--axis:#c2c2c2;--blue:#257de0}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#191919;--ink:#efefef;--sub:#a8a8a8;--grid:#303030;--axis:#474747;--blue:#338ced}}
body{font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:var(--bg);max-width:1120px;margin:32px auto;padding:0 20px}
h1{font-size:26px;margin:0}h2{font-size:19px;margin:32px 0 6px}h3{font-size:15px;margin:0 0 4px}.sub{color:var(--sub)}
.grid-wrap{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:24px;margin-top:14px}
svg{width:100%;height:auto;display:block}svg text{font-size:11px;fill:var(--sub)}
.grid{stroke:var(--grid)}.axis{stroke:var(--axis)}.line{stroke:var(--blue);stroke-width:2;stroke-linecap:round}
.line.part{opacity:.4}.dot{fill:var(--blue);stroke:var(--bg);stroke-width:2}.dot.part{fill:var(--bg);stroke:var(--blue)}.hit{fill:transparent}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid var(--grid);vertical-align:top}th{color:var(--sub);font-weight:600}
#tip{position:fixed;display:none;pointer-events:none;background:var(--ink);color:var(--bg);padding:5px 9px;border-radius:4px;font-size:13px;max-width:260px}
"""
JS = """
const tip=document.getElementById('tip');
document.querySelectorAll('.hit').forEach(h=>{
  h.addEventListener('pointermove',e=>{tip.textContent=h.dataset.tip;tip.style.display='block';
    tip.style.left=Math.min(e.clientX+12,innerWidth-tip.offsetWidth-8)+'px';tip.style.top=Math.max(e.clientY-40,8)+'px';});
  h.addEventListener('pointerleave',()=>{tip.style.display='none';});
});
"""


def notes(r):
    out = [f"{sum(w['n'] for w in r['table'])} signals over {len(r['table'])} weeks, {r['full']} of them fully covered by scans."]
    if not r["enough"]:
        out.append(f"A direction needs {2 * SPAN} fully covered weeks, so none is given yet.")
    if r["undated"]:
        out.append(f"{r['undated']} signals have no publication date and are not in the charts.")
    if r["left_out"]:
        out.append(f"{r['left_out']} signals found only through watchlist searches are left out (add --include-watchlist to count them).")
    return out


def to_html(r):
    e = escape
    shares = [w["counts"][t] / w["n"] for w in r["table"] if w["n"] for t in w["counts"]]
    top = next(v for v in (0.1, 0.2, 0.4, 0.6, 0.8, 1) if v >= max(shares, default=0))
    out = ['<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
           f"<title>Climate Radar: Trends</title><style>{CSS}</style></head><body><h1>Climate Radar: Trends</h1>"
           f'<p class="sub">CONFIDENTIAL · Science Department<br>Made {datetime.now():%d %b %Y}</p>',
           *(f"<p>{e(x)}</p>" for x in notes(r)), "<h2>Direction by theme</h2>",
           f'<p class="sub">Last {SPAN} full weeks compared with the {SPAN} before. "Mentions" is the share of all signals that mention the theme. '
           '"Rated High" is the share of that theme\'s signals DeepSeek rated High.</p>',
           '<div class="scroll"><table><tr><th>Theme</th><th>Mentions</th><th>Before</th><th>Last weeks</th><th>Rated High</th><th>Before</th><th>Last weeks</th></tr>']
    for s in r["summary"]:
        cells = [s["theme"], s["mentions"], share(s["before"], s["before_n"]), share(s["recent"], s["recent_n"]),
                 s["risk"], share(s["high_before"], s["before"]), share(s["high_recent"], s["recent"])]
        out.append("<tr>" + "".join(f"<td>{e(c)}</td>" for c in cells) + "</tr>")
    out.append("</table></div><h2>Share of each week's signals that mention the theme</h2>"
               '<p class="sub">By publication week. Hollow points and faint lines are weeks the scans only partly cover. A signal can mention several themes.</p>'
               '<div class="grid-wrap">')
    out += [f"<div><h3>{e(s['theme'])}</h3>{chart(s['theme'], r['table'], top)}</div>" for s in r["summary"]]
    out.append("</div><h2>Weekly numbers</h2>"
               '<div class="scroll"><table><tr><th>Week of</th><th>All signals</th><th>Rated High</th>'
               + "".join(f"<th>{e(s['theme'])}</th>" for s in r["summary"]) + "</tr>")
    for w in r["table"]:
        out.append(f"<tr><td>{w['week']:%d %b %Y}{'' if w['full'] else ' (incomplete)'}</td><td>{w['n']}</td><td>{w['high']}</td>"
                   + "".join(f"<td>{w['counts'][s['theme']]}</td>" for s in r["summary"]) + "</tr>")
    out.append('</table></div><p class="sub">These numbers describe what DeepSeek Search returned, which is a sample of coverage and not all news. '
               f"With {len(r['summary'])} themes tested, an occasional change can still be chance. Changing the search topics in ClimateRadar.html "
               f"also changes the mix of articles.</p><div id=\"tip\"></div><script>{JS}</script></body></html>")
    return "\n".join(out)


def write_csv(r, path):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["week_of", "fully_covered", "theme", "signals_mentioning", "rated_high", "all_signals_that_week"])
        for wk in r["table"]:
            for t, n in wk["counts"].items():
                w.writerow([wk["week"], "yes" if wk["full"] else "no", t, n, wk["high_counts"][t], wk["n"]])


def main():
    p = argparse.ArgumentParser(description="Climate Radar theme trends, from the signal archive")
    p.add_argument("--weeks", type=int, default=16, help="Weeks to show (default 16)")
    p.add_argument("--include-watchlist", action="store_true", help="Also count signals found only by watchlist searches")
    p.add_argument("--csv", help="Also write the weekly numbers to this CSV file")
    p.add_argument("--output", help="File to write (default reports/trends-<date>.html)")
    p.add_argument("--html", default=str(ar.DEFAULT_HTML), help="Path to ClimateRadar.html (for the theme list)")
    p.add_argument("--db", default=str(ar.DEFAULT_DB), help="Archive file")
    args = p.parse_args()
    if args.weeks < 1:
        raise ar.ArchiveError("--weeks must be 1 or more.")
    themes = load_themes(args.html)
    with closing(ar.connect(args.db, must_exist=True)) as db:
        r = analyse(db, themes, args.weeks, args.include_watchlist, datetime.now(timezone.utc).date())
    out = Path(args.output or ar.ROOT / "reports" / f"trends-{datetime.now():%Y-%m-%d}.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(to_html(r), encoding="utf-8")
    if args.csv:
        write_csv(r, args.csv)
    print("\n".join(notes(r)))
    for s in r["summary"]:
        print(f"  {s['theme']}: mentions {s['mentions'].lower()}; High ratings {s['risk'].lower()}")
    print(f"Saved to {out}", file=sys.stderr)


if __name__ == "__main__":
    ar.run_main(main)
