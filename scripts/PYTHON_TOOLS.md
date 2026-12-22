# Python tools

Run every command from the repository root. On Windows use `python`; on Mac or Linux use `python3`.

| Script | What it does | Needs |
|---|---|---|
| `export_report.py` | One report from a live scan (text, Markdown or JSON) | DeepSeek key |
| `archive_signals.py` | Runs a scan and saves it to the history file | DeepSeek key |
| `weekly_digest.py` | Briefing on the week's High and Medium signals | The history file |
| `trend_analysis.py` | Weekly charts per theme, with a direction | The history file, about 8 weeks of scans |
| `evaluate_ratings.py` | Compares DeepSeek's ratings with yours | The history file, `openpyxl` |
| `compare_texts.py` | Compares two versions of a negotiating text | Nothing online; `pypdf` for PDF files |
| `export_excel.py` | Signals in an Excel workbook for the team | The history file or a JSON report, `openpyxl` |
| `validate_links.py` | Checks that links still work | Internet |

## Set up once

```
pip install -r requirements.txt
setx DEEPSEEK_API_KEY "sk-..."
```

`setx` saves the key for your Windows account, readable by anyone using that account. Open a new Command Prompt afterwards. To set it for one window only, use `set DEEPSEEK_API_KEY=sk-...` instead.

## Keep files private

Everything the scripts produce goes into `reports/`, including the history file `reports/climate_radar_history.db`. `.gitignore` stops Git from adding that folder, but it does **not** stop files you upload by hand on github.com. Never upload the `reports/` folder.

`compare_texts.py` works only on your computer and sends nothing anywhere.

## Each week

```
python scripts/weekly_digest.py --scan
python scripts/trend_analysis.py
```

The first command runs a scan, saves it and writes the digest. Open the digest in a browser; Print > Save as PDF makes a PDF.

To run the digest every Sunday at 08:00 on Windows, change the path and run this once. The computer must be on, and you must be signed in, at that time:

```
schtasks /Create /SC WEEKLY /D SUN /ST 08:00 /TN "Climate Radar digest" /TR "cmd /c cd /d C:\path\to\ClimateRadar && python scripts\weekly_digest.py --scan"
```

- "New" in the digest means Climate Radar first found the article that week. Its publication date is shown beside it.
- Trends give a direction only when there are 8 fully covered weeks and the difference is larger than chance would explain.

## Testing the ratings

```
python scripts/evaluate_ratings.py sample
python scripts/evaluate_ratings.py score reports\rating-sheet-....xlsx
```

The first command writes about 50 articles to an Excel sheet without DeepSeek's answers. Fill in "Your rating", save, and run the second. The result measures agreement with you, not absolute accuracy.

## Comparing drafts

```
python scripts/compare_texts.py old.pdf new.pdf
```

Reads PDF, Word, text and Markdown files. Scanned PDFs cannot be read. Tracked changes in a Word file are read as accepted. The key wording it looks for, and the strong-to-weak order of verbs, are in `LADDERS` and `TERMS` at the top of the script and can be edited. "Weaker" and "stronger" describe the words, not whether a change helps a position.

## Excel for the team

```
python scripts/export_excel.py
python scripts/export_excel.py --risk High --keep-comments reports\signals-2026-12-15.xlsx
```

`--keep-comments` copies Status, Owner and Team comments from an earlier export. An existing file is never replaced.
