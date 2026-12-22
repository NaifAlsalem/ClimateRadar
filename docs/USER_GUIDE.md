# User Guide

## Getting Started

There are three ways to launch Climate Radar.

**Option 1 - Direct file open (simplest)**

Download `ClimateRadar.html` from the repository, double-click it, and it opens in your default browser. No setup required.

**Option 2 - From Git Bash**

```
cd ~/climate-radar
git pull origin main
start ClimateRadar.html
```

**Option 3 - From Command Prompt (Windows)**

```
cd C:\Users\YourName\climate-radar
git pull origin main
start ClimateRadar.html
```

If you do not have the repository on your machine yet, clone it first:

```
git clone https://github.com/NaifAlsalem/ClimateRadar.git
cd ClimateRadar
start ClimateRadar.html
```
Once the file opens, enter the access PIN at the authentication screen. The dashboard loads immediately after.

Chrome or Edge are recommended. The tool works on Firefox and Safari but has been tested most thoroughly on Chromium-based browsers.

---

## Interface Overview (V2.4)

### Header
- **Status pill:** "Not scanned yet", or "Live data · 16/16 searches · 09:34" after a scan. Amber means some searches did not answer.
- **DeepSeek pill:** shows the model and the searches, AI calls and tokens used this session. Click it to open the DeepSeek settings.
- **☀ Light / ☾ Dark:** switches the theme. Your choice is remembered.
- **Export PDF:** downloads the Intel Report of the signals currently shown.

### Left panel
- **Radar:** one dot per signal in view. Inner ring High, then Medium and Low.
- **Counts:** High / Medium / Low / Unrated for the current view.
- **Run scan:** DeepSeek Search looks up articles from the last 30 days, then the DeepSeek AI module assesses every article. Without a working DeepSeek connection the scan does not run and nothing is shown.
- **What DeepSeek searches:** the search topics (one or more per taxonomy category, plus one per watchlist word). An optional box adds the old news feeds; DeepSeek assesses those too.
- **Searches answered:** which searches (and feeds) answered, how many articles were found, removed as duplicates or dropped as too old, and how many DeepSeek assessed.
- **Watchlist:** see below.

### Tabs
- **Signals:** the feed. Filter by search, category (Narrative, Policy, Negotiation, Finance, Alliance, Strategic, Other), date range (7 / 30 / 90 days / any), watchlist matches, and out-of-scope items.
- **Brief:** scan summary, an AI brief with numbered citations (when DeepSeek is set up), and theme counts compared with the previous scan.
- **Decisions library:** fixed reference list of UNFCCC decisions and IPCC reports with source and PDF links. Not updated by scans.

---

## Signal Cards

Each card shows the title, a risk badge (HIGH / MEDIUM / LOW · AI, or OUT OF SCOPE), the DeepSeek reason, source, date ("Date unknown" if none was given), category, and any watchlist matches. Every card was found and assessed by DeepSeek; the page itself rates nothing.

Click a card to open the **signal panel**: article summary, which search found it, the AI assessment with its evidence quote (marked ✓ found in source text or ⚠ not found), and a link to the original article.

---

## Risk levels

Risk levels follow the fixed criteria in `SIGNAL_TAXONOMY.md`, written into the code. The DeepSeek AI module applies them to every article. There is no keyword fallback: an article DeepSeek could not assess is not shown. **Unrated** appears only if DeepSeek judged an article in scope but gave no level. Security, military and market stories are out of scope and hidden unless you tick "Show out of scope".

---

## Watchlist

Words you want to keep an eye on. Add a word and press Enter; click a word to remove it.

- Works before or after a scan; results update straight away.
- Each word shows how many signals match it. "Show only these" filters the feed to matches.
- Each word gets its own DeepSeek search on the next scan.

**Default words:** fossil fuel · CBAM · phase-out

---

## PDF Export (Intel Report)

- Green header on every page: "Climate Radar V2.4: Intel Report", **CONFIDENTIAL** and **Science Department**
- Generated time, and a note on how risk levels were set in this report
- Summary boxes: total, High, Medium, Low, Unrated
- One box per signal, numbered 1 to N: title in its risk colour, date, "Flagged for:", and "Link: HERE"
- Page numbers

> **Tip:** apply filters first; the PDF contains exactly the signals shown.

---

## Access Code Management

The default access code is distributed separately. To change it:

1. Generate a SHA-256 hash of your new code:
   ```bash
   python3 -c "import hashlib; print(hashlib.sha256('NEWCODE'.encode()).hexdigest())"
   ```
2. Open `ClimateRadar.html` in a text editor
3. Find `const HASH="..."` and replace the value with the new hash
4. Save and re-deploy

Never store the PIN in plain text anywhere in the repository. Note that the access code is a convenience gate only: anyone with the file can read the code.
