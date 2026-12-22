#!/usr/bin/env python3
"""
Climate Radar — Signal Archive

Keeps a history of every scan in one small database file, so signals are not
lost when the page is closed. The other scripts (weekly_digest, trend_analysis,
evaluate_ratings, export_excel) read this file.

What is saved for each scan: every article DeepSeek assessed, its risk level,
category, reason and evidence quote, and also the articles DeepSeek judged out
of scope, so that its decisions can be checked later. An article found again in
a later scan is stored once, with one assessment per scan.

The database is reports/climate_radar_history.db. The reports/ folder is in
.gitignore, but a file uploaded by hand on github.com is NOT stopped by
.gitignore, so do not upload it there.

Usage (from the repository root):
    set DEEPSEEK_API_KEY=sk-...                     (Mac/Linux: export DEEPSEEK_API_KEY=sk-...)
    python scripts/archive_signals.py               Run a live scan and save it
    python scripts/archive_signals.py --watch CBAM  Same, with an extra search word
    python scripts/archive_signals.py --from scan.json
                                                    Save a scan made with export_report.py --format json
    python scripts/archive_signals.py --status      What is in the archive
    python scripts/archive_signals.py --find "loss and damage"
                                                    Look up saved signals

Standard library only (Python 3.9+).

© 2026 Dr. Naif Alsalem. All rights reserved.
"""

import argparse
import json
import os
import re
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

import export_report as er

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "reports" / "climate_radar_history.db"
DEFAULT_HTML = ROOT / er.HTML_FILE
RISKS = ["High", "Medium", "Low", "Unrated"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY, scanned_at TEXT NOT NULL UNIQUE, days INTEGER, model TEXT,
    searches_ok INTEGER, searches INTEGER, found INTEGER, assessed INTEGER, out_of_scope INTEGER);
CREATE TABLE IF NOT EXISTS articles (
    id INTEGER PRIMARY KEY, title TEXT NOT NULL, title_key TEXT, summary TEXT, source TEXT,
    published TEXT, link TEXT, first_seen TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS articles_link ON articles(link);
CREATE INDEX IF NOT EXISTS articles_title ON articles(title_key);
CREATE TABLE IF NOT EXISTS assessments (
    scan_id INTEGER NOT NULL REFERENCES scans(id), article_id INTEGER NOT NULL REFERENCES articles(id),
    relevant INTEGER NOT NULL, risk TEXT, category TEXT, reason TEXT, evidence TEXT,
    evidence_found INTEGER, found_by TEXT, PRIMARY KEY (scan_id, article_id));
CREATE TABLE IF NOT EXISTS rating_samples (
    sample_id TEXT NOT NULL, row_no INTEGER NOT NULL, article_id INTEGER NOT NULL REFERENCES articles(id),
    ai_rating TEXT NOT NULL, ai_category TEXT, ai_reason TEXT, group_size INTEGER NOT NULL,
    PRIMARY KEY (sample_id, row_no));
"""


class ArchiveError(Exception):
    """A problem to show the user in plain words."""


# ── Shared helpers (used by the other scripts too) ──────────────────────────

def setup_console():
    """Stop Windows consoles from failing on characters such as – or ’."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def run_main(main):
    """Run a script's main() and show expected problems as one clear line."""
    setup_console()
    try:
        main()
    except (ArchiveError, OSError, sqlite3.DatabaseError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)


def iso(d):
    return d.astimezone(timezone.utc).isoformat(timespec="seconds") if d else None


def connect(path, must_exist=False):
    path = Path(path)
    if must_exist and not path.exists():
        raise ArchiveError(f"No archive at {path}. Run archive_signals.py first to save a scan.")
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def add_scan_options(p):
    p.add_argument("--days", type=int, default=30, help="Search period in days (default 30)")
    p.add_argument("--watch", action="append", default=[], help="Watchlist word; adds one search (repeatable)")
    add_connection_options(p)


def add_connection_options(p):
    p.add_argument("--html", default=str(DEFAULT_HTML), help="Path to ClimateRadar.html")
    p.add_argument("--base", default=os.environ.get("DEEPSEEK_BASE", er.DEFAULT_BASE),
                   help="DeepSeek endpoint or your proxy URL")
    p.add_argument("--model", default=er.DEFAULT_MODEL, choices=["deepseek-flash", "deepseek-v4-pro"])


def live_scan(html, base, model, days=30, watch=()):
    """Run the same scan as export_report.py and return its result."""
    if days < 1:
        raise ArchiveError("--days must be 1 or more.")
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not key and "api.deepseek.com" in base:
        raise ArchiveError("DeepSeek is not set up: set the DEEPSEEK_API_KEY environment variable, or pass --base "
                           "with your proxy URL. Nothing was scanned or saved.")
    try:
        cfg = er.load_page_config(html)
        scan = er.run_scan(er.DeepSeek(base, key, model), cfg, days, list(watch))
    except (RuntimeError, ValueError) as e:
        raise ArchiveError(str(e)) from None
    if scan["found"] and not scan["assessed"]:
        raise ArchiveError("Articles were found but DeepSeek assessed none of them, so nothing was saved.")
    return scan


def load_scan_json(path):
    """Read a report made with export_report.py --format json."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        generated = er.parse_date(data["generated"])
        signals, excluded = data["signals"], data.get("excluded", [])
        expected = data["assessed"] - data["out_of_scope"]
        for s in signals + excluded:
            s["date"] = er.parse_date(s.get("date"))
            s["ai"]["relevant"], s["title"]  # must be there
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ArchiveError(f"{path} is not a report made with export_report.py --format json.") from None
    if not generated:
        raise ArchiveError(f"{path} has no valid scan time.")
    if len(signals) != expected:
        raise ArchiveError(f"{path} holds {len(signals)} of the {expected} signals in that scan, because it was made with "
                           "--risk or --category. Saving part of a scan would distort the trends. "
                           "Make the JSON again without those options.")
    return {**data, "generated": generated, "signals": signals, "excluded": excluded}


# ── Saving ──────────────────────────────────────────────────────────────────

def find_article(db, a):
    """The saved copy of this article: same link, or same headline within 7 days."""
    if a["link"]:
        row = db.execute("SELECT id FROM articles WHERE link = ?", (a["link"],)).fetchone()
        if row:
            return row["id"]
    key = er.norm_title(a["title"])
    if len(key) < 12:  # too short to identify an article
        return None
    for row in db.execute("SELECT id, published FROM articles WHERE title_key = ?", (key,)):
        old = er.parse_date(row["published"])
        if not old or not a["date"] or abs(old - a["date"]) <= timedelta(days=7):
            return row["id"]
    return None


def save_scan(db, scan):
    """Save one scan. Returns (articles new to the archive, articles seen before)."""
    when = iso(scan["generated"])
    if db.execute("SELECT 1 FROM scans WHERE scanned_at = ?", (when,)).fetchone():
        raise ArchiveError(f"The scan of {when} is already in the archive. Nothing was changed.")
    new = seen = 0
    with db:  # all or nothing
        scan_id = db.execute(
            "INSERT INTO scans (scanned_at, days, model, searches_ok, searches, found, assessed, out_of_scope) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (when, *(scan.get(k) for k in ("days", "model", "searches_ok", "searches", "found", "assessed",
                                          "out_of_scope")))).lastrowid
        for a in scan["signals"] + scan.get("excluded", []):
            a = {**a, "link": er.safe_url(a.get("link"))}
            article_id = find_article(db, a)
            if article_id is None:
                new += 1
                article_id = db.execute(
                    "INSERT INTO articles (title, title_key, summary, source, published, link, first_seen) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (a["title"], er.norm_title(a["title"]), a.get("summary", ""), a.get("source", ""),
                     iso(a["date"]), a["link"], when)).lastrowid
            else:
                seen += 1
                # An older scan can be imported after a newer one.
                db.execute("UPDATE articles SET first_seen = MIN(first_seen, ?) WHERE id = ?", (when, article_id))
            ai = a["ai"]
            db.execute("INSERT OR IGNORE INTO assessments VALUES (?,?,?,?,?,?,?,?,?)",
                       (scan_id, article_id, int(bool(ai["relevant"])), ai.get("risk"), ai.get("category"),
                        ai.get("reason"), ai.get("evidence"), int(bool(ai.get("evidence_found"))), a.get("found_by")))
    return new, seen


# ── Reading ─────────────────────────────────────────────────────────────────

def latest_assessments(db, start=None, end=None, relevant_only=True):
    """Each article once, with its most recent assessment made between start and end."""
    rows = db.execute(
        """SELECT a.*, x.relevant, x.risk, x.category, x.reason, x.evidence, x.evidence_found, x.found_by, s.scanned_at
           FROM assessments x JOIN scans s ON s.id = x.scan_id JOIN articles a ON a.id = x.article_id
           WHERE s.scanned_at >= ? AND s.scanned_at <= ? ORDER BY s.scanned_at""",
        (iso(start) or "", iso(end) or "9999")).fetchall()
    latest = {r["id"]: dict(r) for r in rows}  # later scans overwrite earlier ones
    return [r for r in latest.values() if r["relevant"] or not relevant_only]


def sort_signals(rows):
    def key(r):
        d = er.parse_date(r["published"])
        return er.RISK_ORDER.get(r["risk"], 9), -(d.timestamp() if d else 0)
    return sorted(rows, key=key)


def show_status(db):
    scans = db.execute("SELECT * FROM scans ORDER BY scanned_at").fetchall()
    if not scans:
        print("The archive is empty.")
        return
    rows = latest_assessments(db, relevant_only=False)
    signals = [r for r in rows if r["relevant"]]
    print(f"Scans saved: {len(scans)}, from {er.fmt_date(er.parse_date(scans[0]['scanned_at']))} "
          f"to {er.fmt_date(er.parse_date(scans[-1]['scanned_at']))}")
    print(f"Articles: {len(rows)} ({len(signals)} signals, {len(rows) - len(signals)} out of scope)")
    print("Signals by latest rating: " + ", ".join(f"{k} {sum(r['risk'] == k for r in signals)}" for k in RISKS))
    print("\nLast scans:")
    for s in scans[-10:]:
        print(f"  {er.parse_date(s['scanned_at']).astimezone():%d %b %Y %H:%M}  {s['assessed']} assessed of {s['found']} found, "
              f"{s['searches_ok']}/{s['searches']} searches answered, {s['model']}")


def show_matches(db, text):
    pattern = re.compile(r"(?<!\w)" + re.escape(text) + r"(?!\w)", re.I)
    hits = sort_signals(r for r in latest_assessments(db) if pattern.search(f"{r['title']} {r['summary']}"))
    print(f"{len(hits)} saved signal(s) mention \"{text}\".\n")
    for r in hits:
        print(f"[{(r['risk'] or 'Unrated').upper()}] {r['title']}")
        print(f"    {er.fmt_date(er.parse_date(r['published']))} · {r['source']} · {r['category']}")
        print(f"    {r['link'] or 'no link'}\n")


def main():
    p = argparse.ArgumentParser(description="Climate Radar signal archive: save each scan to a history file")
    what = p.add_mutually_exclusive_group()
    what.add_argument("--from", dest="from_json", metavar="FILE", help="Save a JSON report from export_report.py")
    what.add_argument("--status", action="store_true", help="Show what is in the archive")
    what.add_argument("--find", metavar="WORDS", help="Show saved signals that mention these words")
    p.add_argument("--db", default=str(DEFAULT_DB), help="Archive file (default reports/climate_radar_history.db)")
    add_scan_options(p)
    args = p.parse_args()

    if args.status or args.find:
        with closing(connect(args.db, must_exist=True)) as db:
            show_matches(db, args.find) if args.find else show_status(db)
        return
    scan = (load_scan_json(args.from_json) if args.from_json
            else live_scan(args.html, args.base, args.model, args.days, args.watch))
    with closing(connect(args.db)) as db:
        new, seen = save_scan(db, scan)
    print(f"Saved to {args.db}: {new} new article(s), {seen} seen in an earlier scan.")
    if scan["searches_ok"] < scan["searches"]:
        print(f"Warning: only {scan['searches_ok']} of {scan['searches']} searches answered, so this scan is incomplete.")
    if scan["assessed"] < scan["found"]:
        print(f"Note: {scan['found'] - scan['assessed']} of {scan['found']} articles found were not assessed and were not saved.")


if __name__ == "__main__":
    run_main(main)
