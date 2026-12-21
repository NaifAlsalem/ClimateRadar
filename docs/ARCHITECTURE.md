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
│   ├── Signals               - filters, cards, "AI check top 25"
│   ├── Brief                 - scan summary, AI brief with citations, theme counts
│   └── Decisions library     - fixed UNFCCC / IPCC reference list
├── Signal panel              - why flagged, AI assessment + evidence check, source link
└── DeepSeek settings         - endpoint, model, key, test connection
```

## Scan pipeline

1. **Fetch.** About 25 RSS feeds plus Google News searches, 4 at a time, through your own proxy if set, otherwise rotating free public relays (allorigins, rss2json, codetabs, corsproxy). Failed sources get one slower retry.
2. **Clean.** HTML stripped, invalid dates kept as "unknown", only http(s) links kept, duplicate headlines removed.
3. **Classify (coded rules).** Whole-word matching against the topic, out-of-scope, High / Medium / Low and category word lists (see SIGNAL_TAXONOMY.md).
4. **DeepSeek AI module (optional).** Up to 120 of the newest relevant articles from the last 90 days, in batches of 20, get a risk level, category, reason and evidence quote; then the top 30 feed the AI brief.
5. **Display and export.** Filters apply instantly; the PDF contains exactly what is shown.

## What is stored in the browser

Watchlist, theme counts of the last two scans, source-group choice, feed proxy URL, theme, and DeepSeek settings (the key only if "remember" is ticked). No signals or AI results are stored between visits.

## External services

| Service | Used for |
|---|---|
| cdnjs.cloudflare.com | React, ReactDOM, Babel, jsPDF |
| fonts.googleapis.com | Inter and Orbitron fonts |
| RSS feeds and Google News | news items |
| Free relays or your own proxy | reading feeds from the browser |
| api.deepseek.com or your proxy | AI classification and brief |

The page does not read any other file from this repository at run time.
