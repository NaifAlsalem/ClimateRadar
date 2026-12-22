#!/usr/bin/env python3
"""
Climate Radar — Negotiation Text Comparison

Compares two versions of a negotiating text and lists every change, with
changes in key wording first: "shall" to "should", "phase-out" to
"phase-down", brackets added or removed, numbers and years changed, references
to CBDR or national circumstances dropped, and similar.

Everything runs on this computer. The texts are not sent anywhere: not to
DeepSeek, not to any website. That makes it usable for drafts that are not public.

Usage:
    python scripts/compare_texts.py old.pdf new.pdf
    python scripts/compare_texts.py old.docx new.docx --output changes.html
    python scripts/compare_texts.py old.txt new.txt --key-only

Reads .pdf, .docx, .txt and .md. PDF files need: pip install pypdf
Scanned PDFs (pictures of pages) cannot be read; use the Word version or run
text recognition first.

The script finds wording changes. Whether a change helps or harms a position
is for the negotiator to judge.

© 2026 Dr. Naif Alsalem. All rights reserved.
"""

import argparse
import difflib
import re
import sys
import zipfile
from collections import Counter
from datetime import datetime
from html import escape
from pathlib import Path
from xml.etree import ElementTree

import archive_signals as ar

# ── Key wording ─────────────────────────────────────────────────────────────
# Ordered lists run from strongest to weakest, so a swap can be described as
# weaker or stronger. Edit these lists to track other wording.
LADDERS = {
    "Obligation": [("shall", r"shall|must"), ("should", r"should"), ("may", r"may|might|could")],
    "Fossil fuel language": [("phase-out", r"phas(?:e|es|ed|ing)[ -]?out"),
                             ("transition away", r"transition(?:s|ed|ing)? away"),
                             ("phase-down", r"phas(?:e|es|ed|ing)[ -]?down")],
    "Verb that opens the paragraph": [
        ("decides", r"decides"), ("requests", r"requests"), ("urges", r"urges"), ("calls upon", r"calls (?:up)?on"),
        ("encourages", r"encourages"), ("invites", r"invites"), ("takes note", r"takes note(?: of)?|notes")],
}
TERMS = {
    "Qualifier": [("unabated", r"unabated"), ("inefficient", r"inefficient"),
                  ("as appropriate", r"as appropriate"), ("where possible", r"(?:where|if|when) possible"),
                  ("voluntary", r"voluntar(?:y|ily)"), ("legally binding", r"(?:legally )?binding"),
                  ("in line with science", r"best available science|in line with (?:the )?science"),
                  ("1.5 °C", r"1\.5 ?(?:°|º)? ?C?\b")],
    "Equity and differentiation": [
        ("CBDR", r"CBDR(?:-RC)?|common but differentiated responsibilities"), ("equity", r"equity|equitable"),
        ("national circumstances", r"national circumstances"), ("nationally determined", r"nationally determined"),
        ("historical responsibility", r"historical (?:responsibility|responsibilities|emissions)"),
        ("developed country", r"developed[ -]countr(?:y|ies)"), ("developing country", r"developing[ -]countr(?:y|ies)"),
        ("just transition", r"just(?:,[^.;]{0,40})? transitions?"), ("response measures", r"response measures"),
        ("sovereignty", r"sovereign(?:ty)?")],
    "Topic": [("fossil fuel", r"fossil[ -]fuels?"), ("coal", r"coal"), ("oil", r"oil"), ("gas", r"gas"),
              ("methane", r"methane"), ("subsidies", r"subsid(?:y|ies)"), ("net zero", r"net[ -]zero"),
              ("carbon capture", r"carbon capture|CCUS|CCS|abatement"), ("carbon border", r"CBAM|carbon border|unilateral (?:trade )?measures"),
              ("loss and damage", r"loss and damage"), ("grant-based", r"grants?(?:-based)?")],
}


def word_re(pattern):
    return re.compile(r"(?<![\w-])(?:" + pattern + r")(?![\w-])", re.I)


LADDER_RE = {g: [(n, word_re(p)) for n, p in terms] for g, terms in LADDERS.items()}
TERM_RE = {g: [(n, word_re(p)) for n, p in terms] for g, terms in TERMS.items()}
NUMBER_RE = re.compile(r"(?<![\w.])(?:USD ?|US\$ ?|\$|€)?\d+(?:[.,]\d+)*(?: ?(?:%|per cent|percent|billion|million|trillion))?", re.I)
MARKER_RE = re.compile(r"^\s*(\[?\s*(?:\d{1,3}(?:\.\d{1,2})*(?:\s?(?:bis|ter|alt))?[.)]|\((?:[a-z]{1,2}|[ivx]{1,5}|\d{1,2})\)|[•▪–-])\s+)", re.I)


# ── Reading the files ───────────────────────────────────────────────────────

# When a PDF line ends in a hyphen, these keep it ("phase-" + "out").
KEEP_HYPHEN = {"phase", "net", "low", "zero", "non", "long", "short", "medium", "near", "mid", "co", "cross", "carbon", "grant",
               "country", "party", "high", "multi", "well", "climate", "nature", "science", "result", "results", "decision",
               "follow", "gender", "post", "pre", "self", "sub", "human", "energy", "level", "bottom", "top", "so", "cbdr"}


def join_lines(lines):
    text = ""
    for line in lines:
        m = re.search(r"(\w+)-$", text)
        if m and line[:1].islower():
            text = (text if m.group(1).lower() in KEEP_HYPHEN else text[:-1]) + line
        else:
            text = f"{text} {line}".strip()
    return text


def paragraphs_from_lines(lines):
    """Join wrapped lines; start a new paragraph at blank lines and at numbers such as 1. or (a)."""
    out, current = [], []
    for line in [*lines, ""]:
        line = re.sub(r"\s+", " ", line).strip()
        if current and (not line or MARKER_RE.match(line)):
            out.append(join_lines(current))
            current = []
        if line:
            current.append(line)
    return out


def read_docx(path):
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    try:
        with zipfile.ZipFile(path) as z:
            root = ElementTree.fromstring(z.read("word/document.xml"))
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError):
        raise ar.ArchiveError(f"{path} is not a readable Word file.") from None
    out = []
    for p in root.iter(w + "p"):
        # Tracked deletions are stored as delText, so they are left out: this reads the text as if all changes were accepted.
        text = "".join(t.text or "" if t.tag == w + "t" else " " for t in p.iter() if t.tag in (w + "t", w + "tab", w + "br"))
        out.append(re.sub(r"\s+", " ", text).strip())
    return [p for p in out if p]


def read_pdf(path):
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError:
        raise ar.ArchiveError("Reading PDF files needs pypdf. Install it with: pip install pypdf") from None
    try:
        pages = [(page.extract_text() or "").splitlines() for page in PdfReader(path).pages]
    except PyPdfError as e:
        raise ar.ArchiveError(f"{path} could not be read as a PDF: {e}") from None
    if sum(len(line) for page in pages for line in page) < 40 * len(pages):
        raise ar.ArchiveError(f"{path} has almost no readable text. It is probably a scan. Use the Word version, or run text recognition first.")
    # Drop page headers and footers: short lines at the edge of a page that repeat on most pages, and page numbers.
    def shape(line):
        return re.sub(r"\d+", "#", line.strip())
    edge = Counter(s for page in pages for s in {shape(x) for x in page[:3] + page[-3:]})
    lines = []
    for page in pages:
        for i, line in enumerate(page):
            at_edge = i < 3 or i >= len(page) - 3
            repeated = len(pages) >= 3 and len(line) < 90 and edge[shape(line)] > len(pages) / 2
            if at_edge and (repeated or re.fullmatch(r"\s*(?:page )?\d{1,3}(?: of \d+)?\s*", line, re.I)):
                continue
            if line.strip():
                lines.append(line)
    return paragraphs_from_lines(lines)


def read_text(path):
    data = Path(path).read_bytes()
    for enc in ("utf-8-sig", "utf-16", "cp1252") if data[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "cp1252"):
        try:
            return paragraphs_from_lines(data.decode(enc).splitlines())
        except UnicodeDecodeError:
            continue
    raise ar.ArchiveError(f"{path} is not a readable text file.")


def read_file(path):
    ext = Path(path).suffix.lower()
    readers = {".pdf": read_pdf, ".docx": read_docx, ".txt": read_text, ".md": read_text}
    if ext not in readers:
        raise ar.ArchiveError(f"{path}: only .pdf, .docx, .txt and .md files can be read.")
    paragraphs = readers[ext](path)
    if not paragraphs:
        raise ar.ArchiveError(f"{path} contains no text.")
    return paragraphs


# ── Comparing ───────────────────────────────────────────────────────────────

def body(p):
    """The paragraph without its number, so renumbering alone is not reported as a change."""
    p = MARKER_RE.sub(lambda m: "[" if "[" in m.group(1) else "", p, count=1)
    p = p.translate(str.maketrans("’‘“”–—‑\u00a0", "''\"\"--- "))
    return re.sub(r"\s+", " ", p).strip()


def tokens(text):
    return re.findall(r"\w+(?:[.,'’/-]\w+)*|\s+|[^\w\s]", text)


def similarity(a, b):
    ta, tb = ([t.lower() for t in tokens(x) if not t.isspace()] for x in (a, b))
    m = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    return m.ratio() if m.quick_ratio() > 0.45 else 0


def align(old, new):
    """Pair up paragraphs. Returns [(old index or None, new index or None)] in the order of the new text."""
    a, b = [body(p) for p in old], [body(p) for p in new]
    pairs = {}
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            pairs.update(zip(range(j1, j2), range(i1, i2)))
    free_old = [i for i in range(len(a)) if i not in set(pairs.values())]
    free_new = [j for j in range(len(b)) if j not in pairs]
    scored = sorted(((similarity(a[i], b[j]) - 0.05 * abs(i / len(a) - j / len(b)), i, j) for i in free_old for j in free_new), reverse=True)
    used = set()
    for s, i, j in scored:
        if s < 0.5:
            break
        if i not in used and j not in pairs:
            pairs[j] = i
            used.add(i)
    matched = {i: j for j, i in pairs.items()}
    result = []
    for j in range(len(b)):
        result.append((pairs.get(j), j))
    # Put each deleted paragraph after the paragraph that came before it in the old text.
    for i in range(len(a)):
        if i not in matched:
            prev = next((k for k in range(i - 1, -1, -1) if k in matched or any(x == (k, None) for x in result)), None)
            at = 0 if prev is None else 1 + next(n for n, x in enumerate(result) if x[0] == prev)
            result.insert(at, (i, None))
    return result


def moved_pairs(result):
    """New indexes of paragraphs that changed place relative to the others."""
    seq = [(i, j) for i, j in result if i is not None and j is not None]
    # Longest run that kept its order; everything outside it was moved.
    best, back = [], []
    for n, (i, _) in enumerate(seq):
        k = max((m for m in range(n) if seq[m][0] < i), key=lambda m: best[m], default=None)
        best.append(1 + (best[k] if k is not None else 0))
        back.append(k)
    keep, n = set(), max(range(len(seq)), key=lambda m: best[m], default=None)
    while n is not None:
        keep.add(seq[n][1])
        n = back[n]
    return {j for _, j in seq} - keep


def count_terms(regexes, text):
    return Counter({n: len(r.findall(text)) for n, r in regexes if r.search(text)})


def change_words(old, new, name):
    lost, gained = old - new, new - old
    if lost and gained:
        return f"{name}: " + ", ".join(f'"{x}"' for x in lost) + " replaced by " + ", ".join(f'"{x}"' for x in gained)
    return f"{name}: " + "; ".join([f'"{x}" removed' for x in lost] + [f'"{x}" added' for x in gained])


def key_changes(old, new):
    """Plain descriptions of key wording that differs between two paragraphs."""
    out = []
    for name, regexes in LADDER_RE.items():
        a, b = old, new
        if name.startswith("Verb"):  # only the operative verb at the start
            a, b = (" ".join(x.lstrip("[ ").split()[:5]) for x in (old, new))
        ca, cb = count_terms(regexes, a), count_terms(regexes, b)
        if ca != cb:
            text = change_words(ca, cb, name)
            lost, gained = ca - cb, cb - ca
            if len(lost) == 1 and len(gained) == 1:
                order = [n for n, _ in regexes]
                text += " (weaker)" if order.index(next(iter(gained))) > order.index(next(iter(lost))) else " (stronger)"
            out.append(text)
    for name, regexes in TERM_RE.items():
        ca, cb = count_terms(regexes, old), count_terms(regexes, new)
        if ca != cb:
            out.append(change_words(ca, cb, name))
    na, nb = (Counter(re.sub(r"\s+", " ", n) for n in NUMBER_RE.findall(x)) for x in (old, new))
    if na != nb:
        out.append(change_words(na, nb, "Number or year"))
    ba, bb = old.count("["), new.count("[")
    if ba != bb:
        out.append(f"Brackets: {ba} before, {bb} now ({'more' if bb > ba else 'less'} text still in dispute)")
    return out


def diff_words(old, new):
    """[(kind, text)] with kind same / del / ins."""
    a, b = tokens(old), tokens(new)
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            out.append(("same", "".join(a[i1:i2])))
            continue
        out += [("del", "".join(a[i1:i2]))] if i2 > i1 else []
        out += [("ins", "".join(b[j1:j2]))] if j2 > j1 else []
    return out


def compare(old, new):
    result = align(old, new)
    moved = moved_pairs(result)
    changes = []
    for i, j in result:
        a, b = old[i] if i is not None else "", new[j] if j is not None else ""
        ba, bb = body(a), body(b)
        if ba == bb and j not in moved:
            continue
        kind = "Deleted" if j is None else "New" if i is None else "Moved" if ba == bb else "Moved and changed" if j in moved else "Changed"
        changes.append({"kind": kind, "old_no": i, "new_no": j, "old": a, "new": b, "keys": key_changes(ba, bb),
                        "diff": diff_words(ba, bb)})
    return changes


# ── Output ──────────────────────────────────────────────────────────────────

def where(c):
    """The paragraph's own number if it has one, otherwise its position in the file."""
    parts = []
    for side, no in (("old", c["old_no"]), ("new", c["new_no"])):
        if no is not None:
            m = MARKER_RE.match(c[side])
            label = m.group(1).strip(" [") if m else ""
            parts.append(f"{side} text: " + (f"paragraph {label.rstrip('.')}" if re.search(r"\w", label) else f"block {no + 1}"))
    return ", ".join(parts)


def totals(changes):
    c = Counter(x["kind"] for x in changes)
    key = sum(bool(x["keys"]) for x in changes)
    return (f"{len(changes)} paragraphs differ, {key} of them in key wording. "
            f"Changed: {c['Changed'] + c['Moved and changed']}. New: {c['New']}. Deleted: {c['Deleted']}. "
            f"Moved: {c['Moved'] + c['Moved and changed']}.")


def to_markdown(changes, names, key_only):
    out = ["# Text comparison", "", f"Old: {names[0]}  ", f"New: {names[1]}", "", totals(changes), "",
           "~~Struck through~~ = removed. **Bold** = added.", ""]
    for title, group in sections(changes, key_only):
        out += [f"## {title} ({len(group)})", ""]
        for c in group:
            marks = {"same": "{}", "del": "~~{}~~", "ins": "**{}**"}
            text = "".join(re.sub(r"^(\s*)(.*?)(\s*)$", lambda m: m[1] + (marks[k].format(m[2]) if m[2] else "") + m[3], t, flags=re.S)
                           for k, t in c["diff"])
            out += [f"### {c['kind']} ({where(c)})", ""] + [f"- {k}" for k in c["keys"]] + ["", text, ""]
    return "\n".join(out)


def sections(changes, key_only):
    yield "Changes in key wording", [c for c in changes if c["keys"]]
    if not key_only:
        yield "Other changes", [c for c in changes if not c["keys"]]


CSS = """
body{font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif;color:#191919;background:#fff;max-width:860px;margin:32px auto;padding:0 20px}
h1{font-size:26px;margin:0 0 8px}h2{font-size:19px;margin:32px 0 12px;border-bottom:1px solid #c2c2c2;padding-bottom:4px}
.c{margin:0 0 22px;break-inside:avoid;overflow-wrap:anywhere}.head{font-weight:600}.sub{color:#595959}
ul{margin:4px 0;padding-left:20px}.text{background:#f6f6f6;padding:10px 14px;margin:6px 0 0}
del{background:#fbdcdc;color:#8a1212}ins{background:#d8f2dc;color:#0b4f17;text-decoration:underline}
"""


def to_html(changes, names, key_only):
    e = escape
    out = [f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
           f"<title>Text comparison</title><style>{CSS}</style></head><body><h1>Text comparison</h1>"
           f'<p class="sub">Old: {e(names[0])}<br>New: {e(names[1])}<br>Made {datetime.now():%d %b %Y, %H:%M}</p><p>{e(totals(changes))}</p>'
           "<p><del>Struck through</del> = removed. <ins>Underlined</ins> = added.</p>"]
    for title, group in sections(changes, key_only):
        out.append(f"<h2>{title} ({len(group)})</h2>" + ("" if group else "<p>None.</p>"))
        for c in group:
            text = "".join(e(t) if k == "same" else f"<{k}>{e(t)}</{k}>" for k, t in c["diff"])
            keys = "<ul>" + "".join(f"<li>{e(k)}</li>" for k in c["keys"]) + "</ul>" if c["keys"] else ""
            out.append(f'<div class="c"><span class="head">{c["kind"]}</span> <span class="sub">({e(where(c))})</span>{keys}'
                       f'<div class="text">{text}</div></div>')
    out.append('<p class="sub">"Weaker" and "stronger" describe the usual order of the words themselves, not whether a change is good for '
               "any Party. Check the original documents before relying on this comparison.</p></body></html>")
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description="Compare two versions of a negotiating text (runs only on this computer)")
    p.add_argument("old", help="Earlier version (.pdf, .docx, .txt, .md)")
    p.add_argument("new", help="Later version")
    p.add_argument("--key-only", action="store_true", help="Leave out changes that do not touch key wording")
    p.add_argument("--output", help="File to write: .html or .md (default reports/compare-<date and time>.html)")
    args = p.parse_args()
    old, new = read_file(args.old), read_file(args.new)
    changes = compare(old, new)
    names = [Path(args.old).name, Path(args.new).name]
    out = Path(args.output or ar.ROOT / "reports" / f"compare-{datetime.now():%Y%m%d-%H%M%S}.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    write = to_markdown if out.suffix.lower() == ".md" else to_html
    out.write_text(write(changes, names, args.key_only), encoding="utf-8")
    print(f"Compared {len(old)} paragraphs with {len(new)}. {totals(changes)}")
    for c in changes:
        for k in c["keys"]:
            print(f"  {where(c)}: {k}")
    print(f"Saved to {out}", file=sys.stderr)


if __name__ == "__main__":
    ar.run_main(main)
