# DeepSeek setup

Climate Radar uses DeepSeek during each scan (if "Use DeepSeek in each scan" is ticked) and when you press an AI button:

| When | What is sent | What comes back |
|---|---|---|
| **Every scan** | Headline + feed summary of up to 120 of the newest relevant articles (last 90 days), in batches of 20, then the top 30 for the brief | An AI risk level, reason and evidence quote per article, and the brief |
| **AI check top 25** (Signals tab) | Headline + feed summary of up to 25 shown items | Relevant yes/no, risk level, one-sentence reason, and a quote from the item as evidence |
| **Assess with DeepSeek** (signal panel) | The same, for one item | The same |
| **Generate brief** (Brief tab) | Headline + summary of the top 30 shown items | Headline, up to 5 developments and 3 watch points, each citing item numbers |

Nothing else (watchlist, notes, access code) is sent.

## How the page keeps AI output honest

- The model is told to use only the items it is given and to treat them as data, not instructions.
- Low temperature (0.1), thinking mode off, JSON output (`response_format: json_object`).
- Every AI evidence quote is checked against the item text. The page shows **✓ found in source text** or **⚠ not found in source text**.
- Brief points must cite item numbers. Citations to items that were not sent are dropped, and points with no valid citation are marked **no source cited**.
- AI risk levels are labelled **· AI** so they are never confused with keyword flags.
- The AI sees only the headline and the feed summary, not the full article. The page says so.

## Option A: your own key in the browser (quick, single user)

1. Create a key at <https://platform.deepseek.com> and add a small balance.
2. Open Climate Radar, click **DeepSeek: not set up** in the header.
3. Paste the key, keep the endpoint `https://api.deepseek.com`, choose a model, press **Test connection**.
4. Save. Tick "Remember the key on this device" only on your own computer.

The key is visible to anyone who uses that browser profile. Do not do this on a shared or public page.

If **Test connection** says *Could not reach …*, your network or the browser blocked the cross-site call. Use option B.

## Option B: a small proxy holding the key (recommended for a team)

Deploy [`proxy/deepseek-worker.js`](../proxy/deepseek-worker.js) as a Cloudflare Worker (instructions at the top of the file). Then in the settings set the endpoint to the Worker URL and leave the key empty. The key stays on the server and only your site's origin can call it.

The same Worker also fetches news feeds (`/feed?url=…`, allowed feed hosts only). Paste its URL into **Sources > Your feed proxy** and the page stops depending on free public relays, which is the main reason some sources show "NetworkError" or "blocked or offline".

## Models

As of December 2026 the DeepSeek API accepts `deepseek-flash` (default, fast and cheap) and `deepseek-v4-pro`. The older names `deepseek-chat` and `deepseek-reasoner` stopped working on 24 July 2026, so do not use them. See <https://api-docs.deepseek.com/>.

## Error messages

| Message | Meaning |
|---|---|
| 401 | Key rejected. Re-enter it. |
| 402 | Account balance is empty. |
| 422 | Model name not accepted. Pick another in settings. |
| 429 | Too many requests. Wait and retry. |
| 500 / 503 | DeepSeek side problem. Retry later. |
| Could not reach … | Network block or CORS. Use the proxy. |

## Data note

DeepSeek processes requests on its own servers. Only public news text is sent, but check your organisation's rules on using foreign-hosted AI services before relying on this for official work.
