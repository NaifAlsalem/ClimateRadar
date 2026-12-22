#!/usr/bin/env python3
"""
Climate Radar — Rating Evaluation

Tests how often DeepSeek's risk ratings agree with an expert's own judgement.

Step 1: make a rating sheet.
    python scripts/evaluate_ratings.py sample
  Picks about 50 articles from the archive and writes an Excel sheet. DeepSeek's
  answers are deliberately NOT in the sheet, so they cannot influence you.

Step 2: fill in "Your rating" for each article (and "Your category" if you
  like), using the same information DeepSeek had: the title and summary.

Step 3: compare.
    python scripts/evaluate_ratings.py score reports/rating-sheet-....xlsx

How articles are picked: the same number from each DeepSeek level (High, Medium,
Low, Out of scope), because a purely random pick could contain almost no High
articles. The overall agreement is then weighted back to the real mix.

Needs: pip install openpyxl

© 2026 Dr. Naif Alsalem. All rights reserved.
"""

import argparse
import math
import random
import re
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path

import archive_signals as ar
import export_report as er

LEVELS = ["High", "Medium", "Low", "Out of scope"]
HEADERS = ["No.", "Title", "Summary", "Source", "Published", "Link", "Your rating", "Your category", "Notes"]
WIDTHS = [6, 45, 70, 20, 13, 14, 15, 16, 35]


def need_openpyxl():
    try:
        import openpyxl
        return openpyxl
    except ImportError:
        raise ar.ArchiveError("This script needs openpyxl. Install it with: pip install openpyxl") from None


def ai_rating(r):
    return (r["risk"] or "Unrated") if r["relevant"] else "Out of scope"


# ── Step 1: the rating sheet ────────────────────────────────────────────────

def pick(groups, size, rng):
    """Equal numbers from each level; places a small level cannot fill go to the others."""
    chosen, left = [], size
    order = sorted((lv for lv in LEVELS if groups[lv]), key=lambda lv: len(groups[lv]))
    for i, lv in enumerate(order):
        n = min(len(groups[lv]), math.ceil(left / (len(order) - i)))
        chosen += rng.sample(groups[lv], n)
        left -= n
    rng.shuffle(chosen)
    return chosen


def clean(text):
    """Remove control characters that Excel files cannot hold."""
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(text or ""))


def write_sheet(xl, path, sample_id, rows, criteria):
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    wb = xl.Workbook()
    ws = wb.active
    ws.title = "Rate"
    ws.append(HEADERS)
    for i, r in enumerate(rows, 1):
        ws.append([i])
        values = [r["title"], r["summary"], r["source"], er.fmt_date(er.parse_date(r["published"]))]
        for col, v in enumerate(values, 2):
            cell = ws.cell(i + 1, col, clean(v))
            cell.data_type = "s"  # web text starting with "=" must never run as a formula
        if r["link"]:
            cell = ws.cell(i + 1, 6, "Open article")
            cell.hyperlink = r["link"]
            cell.font = Font(color="1B64BE", underline="single")
        for col in range(1, len(HEADERS) + 1):
            ws.cell(i + 1, col).alignment = Alignment(wrap_text=True, vertical="top")
        for col in (7, 8, 9):
            ws.cell(i + 1, col).fill = PatternFill("solid", fgColor="FFF8E1")
    for col, w in enumerate(WIDTHS, 1):
        ws.column_dimensions[xl.utils.get_column_letter(col)].width = w
        ws.cell(1, col).font = Font(bold=True, color="FFFFFF")
        ws.cell(1, col).fill = PatternFill("solid", fgColor="1F2A37")
    ws.freeze_panes = "C2"
    for col, choices in (("G", LEVELS), ("H", er.CATEGORIES)):
        dv = DataValidation(type="list", formula1='"' + ",".join(choices) + '"', allow_blank=True, showErrorMessage=True,
                            error="Please choose from the list.")
        ws.add_data_validation(dv)
        dv.add(f"{col}2:{col}{len(rows) + 1}")
    info = wb.create_sheet("How to rate")
    info.column_dimensions["A"].width = 110
    for line in ["How to rate",
                 "Fill in 'Your rating' for each article. 'Your category' and 'Notes' are optional.",
                 "Judge from the title and summary, because that is all DeepSeek saw. DeepSeek's own answers are left out on purpose.",
                 "Do not change the 'No.' column. You can sort or filter the rows.", "",
                 "The criteria DeepSeek was given:", criteria, "", "Sample: " + sample_id]:
        info.append([line])
        info.cell(info.max_row, 1).alignment = Alignment(wrap_text=True, vertical="top")
    info["A1"].font = info["A6"].font = Font(bold=True)
    wb.create_sheet("_sample").append([sample_id])
    wb["_sample"].sheet_state = "hidden"
    wb.save(path)


def make_sample(args):
    xl = need_openpyxl()
    if args.size < 1:
        raise ar.ArchiveError("--size must be 1 or more.")
    prompt = er.load_page_config(args.html)["triage_prompt"]
    m = re.search(r"SCOPE:.*?(?=\n\s*Return JSON)", prompt, re.S)
    criteria = m.group(0) if m else "See docs/SIGNAL_TAXONOMY.md."
    with closing(ar.connect(args.db, must_exist=True)) as db:
        rows = ar.latest_assessments(db, relevant_only=False)
        groups = {lv: [r for r in rows if ai_rating(r) == lv] for lv in LEVELS}
        chosen = pick(groups, args.size, random.Random(args.seed))
        if not chosen:
            raise ar.ArchiveError("The archive has no rated articles yet.")
        sample_id = f"{datetime.now():%Y%m%d-%H%M%S}"
        out = Path(args.output or ar.ROOT / "reports" / f"rating-sheet-{sample_id}.xlsx")
        if out.exists():
            raise ar.ArchiveError(f"{out} already exists. Choose another --output, so filled-in ratings are not lost.")
        out.parent.mkdir(parents=True, exist_ok=True)
        write_sheet(xl, out, sample_id, chosen, criteria)
        with db:
            db.executemany("INSERT INTO rating_samples VALUES (?,?,?,?,?,?,?)",
                           [(sample_id, i, r["id"], ai_rating(r), r["category"], r["reason"], len(groups[ai_rating(r)]))
                            for i, r in enumerate(chosen, 1)])
    print(f"Rating sheet with {len(chosen)} articles saved to {out}")
    if len(chosen) < args.size:
        print(f"The archive only has {len(chosen)} rated articles, fewer than the {args.size} asked for.")
    empty = [lv for lv in LEVELS if not groups[lv]]
    if empty:
        print("The archive has no articles DeepSeek rated: " + ", ".join(empty) + ". Those levels will not be tested.")
    print(f"Fill in 'Your rating', save, then run: python scripts/evaluate_ratings.py score \"{out}\"")


# ── Step 3: the comparison ──────────────────────────────────────────────────

def read_sheet(xl, path):
    """Return the sample id and {row number: (rating, category, notes)}."""
    try:
        wb = xl.load_workbook(path, data_only=True)
        sample_id = str(wb["_sample"]["A1"].value)
        rows = list(wb["Rate"].iter_rows(values_only=True))
        head = [str(h or "").strip() for h in rows[0]]
        cols = [head.index(h) for h in ("No.", "Your rating", "Your category", "Notes")]
    except FileNotFoundError:
        raise ar.ArchiveError(f"{path} was not found.") from None
    except Exception:
        raise ar.ArchiveError(f"{path} is not a rating sheet made by this script.") from None
    ratings, bad = {}, []
    allowed = {lv.lower(): lv for lv in LEVELS}
    for row in rows[1:]:
        no, rating, category, notes = (row[c] for c in cols)
        if no is None or not str(rating or "").strip():
            continue
        level = allowed.get(str(rating).strip().lower())
        if not level or not str(no).replace(".0", "").isdigit():
            bad.append(f"No. {no}: \"{rating}\"")
            continue
        ratings[int(float(no))] = (level, str(category or "").strip(), str(notes or "").strip())
    if bad:
        raise ar.ArchiveError("These ratings are not one of " + ", ".join(LEVELS) + ": " + "; ".join(bad))
    return sample_id, ratings


def wilson(k, n):
    """95% range for a share, reliable for small samples."""
    z, p = 1.96, k / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0, mid - half), min(1, mid + half)


def weighted_agreement(pairs, sizes):
    """Agreement weighted to the archive's real mix of levels, with a 95% range."""
    total = sum(sizes.values())
    est = var = 0
    for lv, size in sizes.items():
        group = [p for p in pairs if p["ai"] == lv]
        hits, n = sum(p["ai"] == p["you"] for p in group), len(group)
        est += size / total * hits / n
        q = (hits + 1) / (n + 2)  # keeps the range honest when a small group agrees fully
        var += (size / total) ** 2 * q * (1 - q) / n * (1 - n / size if size > n else 0)
    half = 1.96 * math.sqrt(var)
    return est, max(0, est - half), min(1, est + half)


def pct(x):
    return f"{100 * x:.0f}%"


def build_report(pairs, total_rows, sample_id):
    sizes = {p["ai"]: p["size"] for p in pairs}
    n, agree = len(pairs), sum(p["ai"] == p["you"] for p in pairs)
    est, lo, hi = weighted_agreement(pairs, sizes)
    out = ["# Climate Radar: Rating Evaluation", "",
           f"Sample {sample_id}. {n} of {total_rows} articles rated by you. Report made {datetime.now():%d %b %Y}.", "",
           "## Overall agreement", "",
           f"DeepSeek gave the same rating as you for **{agree} of {n}** articles in the sheet.", "",
           f"Weighted to the archive's real mix of levels, estimated agreement is **{pct(est)}** (likely between {pct(lo)} and {pct(hi)})."]
    if n < 30:
        out += ["", f"Only {n} articles were rated, so treat every percentage here as a rough indication."]
    missing = [lv for lv in LEVELS if lv not in sizes]
    if missing:
        out += ["", "Not tested (no rated articles DeepSeek placed there): " + ", ".join(missing) + "."]

    out += ["", "## When DeepSeek says a level, how often do you agree?", "",
            "| DeepSeek's level | You agreed | Share | Likely range |", "|---|---|---|---|"]
    for lv in sizes_order(sizes):
        g = [p for p in pairs if p["ai"] == lv]
        k = sum(p["you"] == lv for p in g)
        a, b = wilson(k, len(g))
        out.append(f"| {lv} | {k} of {len(g)} | {pct(k / len(g))} | {pct(a)} to {pct(b)} |")

    out += ["", "## Every combination", "", "Rows are DeepSeek's rating, columns are yours.", "",
            "| DeepSeek | " + " | ".join("You: " + lv for lv in LEVELS) + " |", "|---" * (len(LEVELS) + 1) + "|"]
    for ai in sizes_order(sizes):
        out.append(f"| {ai} | " + " | ".join(str(sum(p["ai"] == ai and p["you"] == you for p in pairs)) for you in LEVELS) + " |")

    under = [p for p in pairs if LEVELS.index(p["ai"]) > LEVELS.index(p["you"])]
    over = [p for p in pairs if LEVELS.index(p["ai"]) < LEVELS.index(p["you"])]
    missed = [p for p in under if p["you"] == "High"]
    out += ["", "## Direction of the differences", "",
            f"- DeepSeek rated **lower** than you: {len(under)}. This is the riskier kind, because a signal can be overlooked.",
            f"- DeepSeek rated **higher** than you: {len(over)}.",
            f"- Articles you rated High that DeepSeek did not: {len(missed)} of {sum(p['you'] == 'High' for p in pairs)}."]
    cats = [p for p in pairs if p["your_category"] and p["you"] != "Out of scope" and p["ai"] != "Out of scope"]
    if cats:
        k = sum(p["your_category"].lower() == (p["ai_category"] or "").lower() for p in cats)
        out.append(f"- Same category as you: {k} of {len(cats)} in-scope articles where you gave one.")

    for name, group in (("DeepSeek rated lower than you", under), ("DeepSeek rated higher than you", over)):
        out += ["", f"## {name}", ""] + ([] if group else ["None."])
        for p in sorted(group, key=lambda p: -abs(LEVELS.index(p["ai"]) - LEVELS.index(p["you"]))):
            out += [f"- No. {p['no']}: {p['title']}", f"  - You: {p['you']}. DeepSeek: {p['ai']}.",
                    f"  - DeepSeek's reason: {p['ai_reason'] or 'none given'}"]
            out += [f"  - Your note: {p['notes']}"] if p["notes"] else []
    out += ["", "## How to read this", "",
            "Your ratings are treated as the reference. This measures agreement with one expert, not absolute accuracy: "
            "two experts would also disagree on some articles. The result covers the articles in the archive and the "
            "DeepSeek model used for those scans.", ""]
    return "\n".join(out)


def sizes_order(sizes):
    return [lv for lv in LEVELS if lv in sizes]


def score(args):
    xl = need_openpyxl()
    sample_id, ratings = read_sheet(xl, args.sheet)
    with closing(ar.connect(args.db, must_exist=True)) as db:
        rows = db.execute("SELECT s.*, a.title FROM rating_samples s JOIN articles a ON a.id = s.article_id "
                          "WHERE s.sample_id = ? ORDER BY s.row_no", (sample_id,)).fetchall()
    if not rows:
        raise ar.ArchiveError("This sheet was made from a different archive file. Pass that file with --db.")
    pairs = [{"no": r["row_no"], "title": r["title"], "ai": r["ai_rating"], "ai_category": r["ai_category"],
              "ai_reason": r["ai_reason"], "size": r["group_size"], "you": ratings[r["row_no"]][0],
              "your_category": ratings[r["row_no"]][1], "notes": ratings[r["row_no"]][2]}
             for r in rows if r["row_no"] in ratings]
    if not pairs:
        raise ar.ArchiveError("No article in this sheet has a rating yet. Fill in the 'Your rating' column and save it.")
    report = build_report(pairs, len(rows), sample_id)
    out = Path(args.output or ar.ROOT / "reports" / f"rating-evaluation-{sample_id}.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(report)
    print(f"Saved to {out}", file=sys.stderr)


def main():
    p = argparse.ArgumentParser(description="Compare DeepSeek's risk ratings with your own")
    sub = p.add_subparsers(dest="step", required=True)
    s = sub.add_parser("sample", help="Step 1: make the rating sheet")
    s.add_argument("--size", type=int, default=50, help="Number of articles (default 50)")
    s.add_argument("--seed", type=int, help="Fix the random pick, to repeat it exactly")
    s.add_argument("--html", default=str(ar.DEFAULT_HTML), help="Path to ClimateRadar.html")
    s.set_defaults(run=make_sample)
    c = sub.add_parser("score", help="Step 3: compare your ratings with DeepSeek's")
    c.add_argument("sheet", help="The filled-in rating sheet")
    c.set_defaults(run=score)
    for x in (s, c):
        x.add_argument("--db", default=str(ar.DEFAULT_DB), help="Archive file")
        x.add_argument("--output", help="File to write")
    args = p.parse_args()
    try:
        args.run(args)
    except ValueError as e:
        raise ar.ArchiveError(str(e)) from None


if __name__ == "__main__":
    ar.run_main(main)
