# Technical Architecture

## Overview

Climate Radar is built as a single HTML file. There is no build process, no package manager, no server to configure - just open the file in a browser, enter the access PIN, and you are looking at live climate intelligence within seconds.
React and Babel, two lightweight JavaScript libraries, handle everything that updates in real time. Both load silently when you open the file, with nothing to install and nothing to configure.
This was a deliberate architectural choice. 

A tool that requires a developer to set up is a tool that does not get used during a negotiation session. By keeping everything inside a single file, any team member can open it on any laptop, in any location, without depending on IT support or a dedicated server. The file is also easy to version, share securely, and update without breaking anything.

The tradeoff is that this is client-side software, not a hardened system. It is built for operational speed and accessibility. When the use case evolves to require multi-user access, persistent storage, or tighter security controls, the architecture can grow with it.

---

## Component Map (V2.4)

```
App (root)
├── Access gate               - SHA-256 hash check, session only
├── Header                    - status pill, DeepSeek pill (calls/tokens), theme toggle, Export PDF
├── Side panel
│   ├── Radar (canvas)        - one dot per visible signal, ring = risk level
│   ├── Counts                - High / Medium / Low / Unrated
│   ├── Run scan              - fetch → clean → de-duplicate → classify → DeepSeek (optional)
│   ├── Sources               - source groups, own feed proxy
│   ├── Sources responded     - per-feed status and scan statistics
│   └── Watchlist             - live match counts
├── Tabs
│   ├── Signals               - filters, cards (DeepSeek-assessed only)
│   ├── Brief                 - scan summary, AI brief with citations, theme counts
│   └── Decisions library     - fixed UNFCCC / IPCC reference list
├── Signal panel              - why flagged, AI assessment + evidence check, source link
└── DeepSeek settings         - endpoint, model, key, test connection
```

## Scan pipeline

1. **Check DeepSeek.** If no working DeepSeek connection is set up, the scan stops and nothing is shown. The page has no built-in or saved findings.
2. **Look up (DeepSeek Search).** One query per search topic (from SIGNAL_TAXONOMY.md) plus one per watchlist word, last 30 days, 3 at a time. Optional: the RSS feeds as extra input.
3. **Clean.** Only http(s) links kept, duplicate headlines and URLs removed, articles older than 30 days dropped. No rating happens here.
4. **Assess (DeepSeek AI model).** Up to 160 articles, in batches of 20, get in-scope yes/no, risk level, category, reason and evidence quote. Articles the model did not assess are not shown. The top 30 feed the AI brief.
5. **Display and export.** Filters apply instantly; the PDF contains exactly what is shown.

## What is stored in the browser

Watchlist, theme counts of the last two scans, the news-feed option and feed groups, feed proxy URL, theme, and DeepSeek settings (the key only if "remember" is ticked). No signals or AI results are stored between visits.

## External services

| Service | Used for |
|---|---|
| cdnjs.cloudflare.com | React, ReactDOM, Babel, jsPDF |
| fonts.googleapis.com | Inter and Orbitron fonts |
| api.deepseek.com or your proxy: `/v1/tools/search` | DeepSeek Search: finding the articles |
| api.deepseek.com or your proxy: `/chat/completions` | DeepSeek AI model: assessing articles and writing the brief |
| RSS feeds, through free relays or your proxy | optional extra articles (also assessed by DeepSeek) |

The page does not read any other file from this repository at run time.
