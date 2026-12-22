# Beyond a single HTML file: options for Climate Radar

The single `ClimateRadar.html` page is easy to share, but it has hard limits:

- **Feeds go through free public relays** (allorigins, rss2json, codetabs). They are slow, rate-limited and sometimes down, so scans are unreliable.
- **No memory between scans.** Trends can only compare with the last scan in the same browser, so real trend analysis (weeks, months) is impossible.
- **No real access control.** The access code is checked in the browser. Anyone with the file can read the code and the data.
- **AI key handling.** A browser page cannot keep an API key secret.
- **Babel compiles the code in the browser** on every load, which is slow on phones.

## Options

| | Option | What it is | Good for | Effort | Running cost |
|---|---|---|---|---|---|
| 1 | **Static page + small proxy** | Keep `ClimateRadar.html` on GitHub Pages; add one Cloudflare Worker that fetches feeds and calls DeepSeek | Quick fix for reliability and key safety | 1–2 days | Free tier |
| 2 | **Web app with backend and database** *(recommended)* | Front end (React/Vite) + backend (Python FastAPI) that collects feeds on a schedule, stores every item, runs DeepSeek server-side, and has real logins (Microsoft Entra ID / SSO) | A team tool with history, real trends, notes, roles, and an audit trail | 3–6 weeks | Small VM or managed service, roughly $20–60/month plus AI usage |
| 3 | **Python analyst app (Streamlit)** | Same backend logic, quick dashboard UI in Python | Fast prototyping by an analyst who knows Python | 1–2 weeks | Similar to 2 |
| 4 | **Scheduled digest, no UI** | A job (GitHub Actions or cron) that runs each morning, scans, asks DeepSeek for a brief, and emails a PDF or posts to Teams | Busy readers who only want the summary | 2–4 days | Near zero |
| 5 | **Desktop app (Tauri or Electron)** | Wrap the page as an installable app with local storage and a locally kept key | Offline use, single users | 1–2 weeks | None, but each user installs updates |
| 6 | **Microsoft 365 stack** | Power Automate collects feeds into SharePoint lists, Power BI shows dashboards, Copilot or Azure OpenAI writes summaries | If the agency is standardised on M365 and wants IT-managed hosting | 2–4 weeks | Existing licences |

## Recommendation

1. **Now:** option 1 (the proxy in `proxy/deepseek-worker.js` is the start of it). It fixes the two most visible problems, unreliable scans and the exposed key, with almost no change for users.
2. **Next:** add option 4, a daily digest. It is cheap and gives most readers what they need without opening the dashboard.
3. **When the team relies on it:** move to option 2. Storing every item is what makes real trend lines, "what changed since last week", team annotations, and an Arabic interface practical. It also gives proper sign-in instead of a shared code.

## What option 2 would look like

```
[Scheduler, every 2h] -> [Collector: RSS, UNFCCC, IEA pages] -> [Database: items, sources, scans]
                                                          |
                                                          v
                                    [Analysis: keyword rules + DeepSeek triage, cached per item]
                                                          |
[Browser: React dashboard] <-- [API: FastAPI, SSO login, roles] --> [Daily brief: PDF / email / Teams]
```

Key design points:

- Each item is analysed once and the result is stored, so AI cost stays low and results do not change on every reload.
- Keep the evidence quote and model name with every AI result, as the current page does.
- Host in-region if your organisation's data rules require it.
