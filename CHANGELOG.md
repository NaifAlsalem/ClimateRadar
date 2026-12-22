# Changelog

All notable changes to Climate Radar are documented here.
>- Note: Please contact: Naif Alsalem, for any contribution on GitHub. 

---


## [2.4.1] - 2026-12-22

### Changed
- **DeepSeek now finds and assesses every signal.** Each scan uses DeepSeek Search (`/v1/tools/search`) to look up articles from the last 30 days, then the DeepSeek AI model assesses each one against SIGNAL_TAXONOMY.md.
- **No AI, no signals.** Without a working DeepSeek connection the scan does not run and the page shows nothing. Coded keyword ratings were removed from the display, the PDF and the brief.
- News feeds are now optional ("Also read news feeds", off by default) and their articles are also assessed by DeepSeek.
- Test connection checks both the AI model and DeepSeek Search. The header counts searches, AI calls and tokens.
- PDF: signal titles wrap before the risk label, so they never run into it.
- The proxy forwards `/v1/tools/search`.
- The page is now `ClimateRadar.html` (tab title "ClimateRadar"). `index.html` redirects to it, so the GitHub Pages address keeps working.
- Dark mode is the default; light mode stays one click away and is remembered.
- Passcode page subtitle reads "Negotiation rapid support".

### Removed
- "AI check top 25" button and the "Use DeepSeek in each scan" switch (DeepSeek is now always used).

## [2.4.0] — 2026-12-21

### Added
- DeepSeek integration: AI check of up to 25 signals, per-signal assessment, and an AI brief with item citations. Settings panel with a **Test connection** button and clear error messages. Uses the current `deepseek-flash` / `deepseek-v4-pro` models.
- Evidence check: every AI quote is matched against the source text; brief points without a valid citation are marked.
- Optional Cloudflare Worker proxy (`proxy/deepseek-worker.js`) so the API key is not stored in the browser.
- Source health panel: which feeds responded, how many items were fetched, removed as duplicates or dropped as off-topic.
- "Why it is here" on every signal: the exact words that triggered its topic and risk flag.
- `docs/DEEPSEEK_SETUP.md` and `docs/PLATFORM_OPTIONS.md`.
- DeepSeek now runs as part of each scan: it reviews up to 120 of the newest relevant articles and writes the brief automatically (can be switched off).
- Sources expanded from 9 to 25 feeds plus one Google News search per watchlist word, in groups you can switch on and off: climate news, UN and negotiations (incl. IISD ENB), oil/gas/energy markets, Gulf and Middle East, and Google News searches.
- DeepSeek call and token counter in the header.
- More reliable feed fetching: 5 public relays tried in rotating order, a slower retry pass for sources that failed, clearer error text, and an optional own feed proxy (`/feed` route in `proxy/deepseek-worker.js`).
- Items with no risk words are now "Unrated" (grey) instead of defaulting to Medium.
- Title is now "Climate Radar V2.4"; larger title and a gold subtitle.
- Light and dark mode toggle in the header (remembers your choice; follows the device setting the first time).
- Watchlist works before or after a scan with no rescan needed, shows a match count per word, and brings back off-topic articles that contain a watchlist word.

### Changed
- Simpler layout: three tabs (Signals, Brief, Decisions library); keyword watch merged into a Watchlist filter; filters are dropdowns; readable font sizes.
- Feeds are fetched in parallel with working timeouts (scans no longer hang).
- Off-topic items (e.g. sport) and duplicate headlines are removed.
- Keyword matching uses whole words ("law" no longer matches "flaw", "fund" no longer matches "fundamental").
- Narrative Shift Index replaced by raw theme counts compared with the previous scan.
- Decisions library: corrected the COP27, COP29 NCQG, Loss and Damage Fund, Paris Article 9 and AR7 timeline entries.

### Removed (these could mislead)
- Curated fallback "signals" whose dates were always set to 1–17 days ago, so made-up or old items looked like fresh news when live feeds failed.
- Permanent blinking "LIVE" label and the "GST" time label (it showed local time). Status now reflects the real scan.
- "VERIFIED" link check (a no-cors request cannot verify a link).
- Fixed Strategic Brief text that looked like analysis but never changed.
- Invented trend percentages on the first scan.
- Items with no date are shown as "Date unknown" instead of today.
- Third-party visit counter (gnrcounter) that sent visitor data to an outside service, and the right-click / DevTools blocker.
- Dead Reuters feed.

### Repository
- Outdated files moved to `archive/` (nothing deleted): V2.1 `index.html`, README, CHANGELOG, CONTRIBUTING and docs; `scripts/`, `config/radar_config.json`, `data/signal_template.json`. See `archive/README.md`.
- Docs, README and CONTRIBUTING updated for V2.4.

### Security
- Feed links are only opened if they are http(s), blocking `javascript:` links from feeds.

---

## [2.1.0] — 2026-05-06

### Added
- Dynamic date system where all signal dates now calculated relative to today using `daysAgo(n)` helper.
- Sources Scanned counter increments with each RUN NEW SCAN (+12 to +50 per run).
- Scan run counter displayed below radar.
- RECENT ONLY toggle (≤90-day filter) with  indicator.

### Changed
- PDF footer line now bold red with red separator line above
- Methane signal updated to COP30 2025 UNEP/GMP Ministerial source (Nov 2025)
- All signal links updated to specific deep-link pages

### Fixed
- Search bar now works across all tabs including Keyword Results
- Search auto-switches from Strategic Brief tab to Intelligence Feed on keystroke
- ✕ clear button added to search input
- Arabic text removed from PDF (jsPDF rendering incompatibility)

---

## [2.0.0] — 2026-04-15

### Added
- PIN authentication with SHA-256 hashing and session persistence
- Anti-theft measures: right-click disabled, DevTools shortcuts blocked
- Link verification system (HEAD check with 7s timeout + RE-CHECK button)
- `linkLabel` and `linkNote` fields (specific source page and section references)
- Freshness badge system: NEW / RECENT / Xd AGO / STALE
- Three-column layout with radar as centered hero element
- Risk legend below radar

### Changed
- Radar moved to center column with 340px canvas and radial background glow
- Left column: Threat Matrix + Narrative Shift Index
- Right column: full intelligence feed

---

## [1.5.0] — 2026-03-03

### Added
- Keyword Watch bar with persistent keyword chips
- KEYWORD RESULTS tab with matched keyword highlighting
- `filteredKw` state for search-within-keyword-results

### Changed
- Radar blips now reflect filtered alert list (golden-angle spread)
- Radar signal count label updates dynamically with filter

---

## [1.0.0] — 2026-02-01

### Initial Release
- Live radar canvas with animated sweep
- Intelligence Feed with 10 climate signals
- Threat Matrix, Narrative Shift Index
- RUN NEW SCAN button with animated messages
- PDF export via jsPDF
- Category filter chips, search bar
- Strategic Brief tab
- Signal Detail panel with source link
