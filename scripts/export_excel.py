#!/usr/bin/env python3
"""
Climate Radar — Excel Export

Writes archived signals to an Excel workbook the team can filter, sort and
comment on. Three sheets: Signals, Summary and About.

The "Status", "Owner" and "Team comments" columns are for your team. To bring
them into a newer export, pass the older file with --keep-comments.

Usage (from the repository root):
    python scripts/export_excel.py
    python scripts/export_excel.py --days 7 --risk High --risk Medium
    python scripts/export_excel.py --category Negotiation
    python scripts/export_excel.py --from scan.json        (a JSON report, no archive needed)
    python scripts/export_excel.py --keep-comments reports/signals-2026-12-15.xlsx

Needs: pip install openpyxl

© 2026 Dr. Naif Alsalem. All rights reserved.
"""

import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

import archive_signals as ar
import export_report as er
from evaluate_ratings import clean, need_openpyxl

TEAM = ["Status", "Owner", "Team comments"]
COLUMNS = [("Risk", 11), ("Title", 50), ("Category", 14), ("Published", 13), ("Source", 22), ("Reason", 50),
           ("Evidence quote", 40), ("Quote check", 16), ("Link", 14), ("First found", 13),
           ("Status", 14), ("Owner", 16), ("Team comments", 40), ("Key", 10)]
FILLS = {"High": "F8D7D7", "Medium": "FDEFC8", "Low": "D6F0DA", "Unrated": "E7E7E7"}
STATUSES = ["To review", "In progress", "Done", "Not relevant"]


def rows_from_json(path):
    scan = ar.load_scan_json(path)
    return [{"title": s["title"], "source": s.get("source"), "published": ar.iso(s["date"]), "link": er.safe_url(s.get("link")),
             "first_seen": ar.iso(scan["generated"]), **{k: s["ai"].get(k) for k in ("risk", "category", "reason", "evidence",
                                                                                "evidence_found")}} for s in scan["signals"]]


def row_key(r):
    return clean(r["link"] or er.norm_title(r["title"]) or r["title"])


def read_comments(xl, path):
    """{key: (status, owner, comments)} for every row the team filled in."""
    try:
        rows = list(xl.load_workbook(path, data_only=True)["Signals"].iter_rows(values_only=True))
        head = list(rows[0])
        cols, key = [head.index(t) for t in TEAM], head.index("Key")
    except FileNotFoundError:
        raise ar.ArchiveError(f"{path} was not found.") from None
    except Exception:
        raise ar.ArchiveError(f"{path} is not a workbook made by this script.") from None
    found = {str(r[key]): tuple(r[c] for c in cols) for r in rows[1:] if r[key] is not None}
    return {k: v for k, v in found.items() if any(x not in (None, "") for x in v)}


def as_date(text):
    d = er.parse_date(text)
    return d.replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0) if d else None


def write_workbook(xl, path, rows, comments, scope):
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    letter = xl.utils.get_column_letter
    names = [c for c, _ in COLUMNS]
    col = {name: i for i, name in enumerate(names, 1)}
    head_font, head_fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F2A37")

    wb = xl.Workbook()
    ws = wb.active
    ws.title = "Signals"
    ws.append(names)
    for i, r in enumerate(rows, 2):
        check = "" if not r["evidence"] else "Found in text" if r["evidence_found"] else "NOT found in text"
        team = comments.get(row_key(r), ("", "", ""))
        values = {"Risk": r["risk"] or "Unrated", "Title": r["title"], "Category": r["category"],
                  "Published": as_date(r["published"]) or "Date unknown", "Source": r["source"], "Reason": r["reason"],
                  "Evidence quote": r["evidence"], "Quote check": check, "Link": "Open article" if r["link"] else "",
                  "First found": as_date(r["first_seen"]), "Key": row_key(r), **dict(zip(TEAM, team))}
        for name in names:
            v = values[name]
            cell = ws.cell(i, col[name], clean(v) if v is None or isinstance(v, str) else v)
            if isinstance(v, str):
                cell.data_type = "s"  # web text starting with "=" must never run as a formula
            elif isinstance(v, datetime):
                cell.number_format = "dd mmm yyyy"
            cell.alignment = Alignment(wrap_text=name != "Key", vertical="top")
        ws.cell(i, col["Risk"]).fill = PatternFill("solid", fgColor=FILLS.get(values["Risk"], "FFFFFF"))
        if r["link"]:
            ws.cell(i, col["Link"]).hyperlink = r["link"]
            ws.cell(i, col["Link"]).font = Font(color="1B64BE", underline="single")
    for i, (name, width) in enumerate(COLUMNS, 1):
        ws.column_dimensions[letter(i)].width = width
        ws.cell(1, i).font, ws.cell(1, i).fill = head_font, head_fill
        ws.cell(1, i).alignment = Alignment(vertical="center")
    ws.column_dimensions[letter(col["Key"])].hidden = True
    ws.freeze_panes = "C2"
    last = len(rows) + 1
    ws.auto_filter.ref = f"A1:{letter(len(names))}{last}"
    dv = DataValidation(type="list", formula1='"' + ",".join(STATUSES) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"{letter(col['Status'])}2:{letter(col['Status'])}{last}")
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr = xl.worksheet.properties.PageSetupProperties(fitToPage=True)
    ws.print_title_rows = "1:1"

    sm = wb.create_sheet("Summary")
    sm.append(["Category"] + ar.RISKS + ["Total"])
    cats = er.CATEGORIES + ["Other"]
    risk_ref, cat_ref = (f"Signals!${letter(col[c])}$2:${letter(col[c])}${last}" for c in ("Risk", "Category"))
    for i, c in enumerate(cats, 2):
        sm.append([c] + [f'=COUNTIFS({cat_ref},$A{i},{risk_ref},{letter(j)}$1)' for j in range(2, 6)] + [f"=SUM(B{i}:E{i})"])
    sm.append(["Total"] + [f"=SUM({letter(j)}2:{letter(j)}{len(cats) + 1})" for j in range(2, 7)])
    for i in range(1, 7):
        sm.cell(1, i).font, sm.cell(1, i).fill = head_font, head_fill
        sm.cell(len(cats) + 2, i).font = Font(bold=True)
        sm.column_dimensions[letter(i)].width = 14

    about = wb.create_sheet("About")
    about.column_dimensions["A"].width = 100
    for line in ["Climate Radar: signals export", "CONFIDENTIAL · Science Department",
                 f"Made {datetime.now():%d %b %Y, %H:%M}. {scope}", er.NOTE,
                 "Each signal shows its most recent DeepSeek rating. Status, Owner and Team comments are filled in by your team."]:
        about.append([line])
        about.cell(about.max_row, 1).alignment = Alignment(wrap_text=True, vertical="top")
    about["A1"].font = Font(bold=True, size=14)
    wb.save(path)


def main():
    p = argparse.ArgumentParser(description="Climate Radar signals in Excel")
    p.add_argument("--from", dest="from_json", metavar="FILE", help="Use a JSON report instead of the archive")
    p.add_argument("--days", type=int, help="Only signals found by scans in the last N days (archive only)")
    p.add_argument("--risk", action="append", choices=ar.RISKS, help="Only this level (repeatable)")
    p.add_argument("--category", action="append", choices=er.CATEGORIES + ["Other"], help="Only this category (repeatable)")
    p.add_argument("--keep-comments", metavar="FILE", help="Carry the team columns over from an earlier export")
    p.add_argument("--output", help="File to write (default reports/signals-<date>.xlsx)")
    p.add_argument("--db", default=str(ar.DEFAULT_DB), help="Archive file")
    args = p.parse_args()
    if args.from_json and args.days:
        p.error("--days works with the archive, not with --from")
    xl = need_openpyxl()

    if args.from_json:
        rows = rows_from_json(args.from_json)
    else:
        with closing(ar.connect(args.db, must_exist=True)) as db:
            rows = ar.latest_assessments(db, datetime.now(timezone.utc) - timedelta(days=args.days) if args.days else None)
    rows = ar.sort_signals(r for r in rows if (not args.risk or (r["risk"] or "Unrated") in args.risk)
                           and (not args.category or r["category"] in args.category))
    if not rows:
        raise ar.ArchiveError("No signals match, so no workbook was written.")
    comments = read_comments(xl, args.keep_comments) if args.keep_comments else {}

    out = Path(args.output or ar.ROOT / "reports" / f"signals-{datetime.now():%Y-%m-%d}.xlsx")
    if out.exists():
        raise ar.ArchiveError(f"{out} already exists and may hold team comments, so it was not replaced. "
                              "Choose another name with --output.")
    out.parent.mkdir(parents=True, exist_ok=True)
    scope = " ".join([f"{len(rows)} signals.", f"Found in the last {args.days} days." if args.days else "",
                      f"Risk: {', '.join(args.risk)}." if args.risk else "",
                      f"Category: {', '.join(args.category)}." if args.category else ""])
    write_workbook(xl, out, rows, comments, " ".join(scope.split()))
    print(f"{len(rows)} signals saved to {out}")
    if comments:
        kept = len(set(comments) & {row_key(r) for r in rows})
        print(f"Team columns carried over for {kept} signal(s).")
        if kept < len(comments):
            print(f"{len(comments) - kept} commented signal(s) are not in this export, so their comments stay only in {args.keep_comments}.")


if __name__ == "__main__":
    ar.run_main(main)
