# DeepSeek setup

Climate Radar needs DeepSeek. Without a working connection the scan does not run and no signals are shown: the page has no built-in or saved findings and does not rate anything itself.

| When | What DeepSeek does | What comes back |
|---|---|---|
| **Every scan, step 1** | **DeepSeek Search** (`POST /v1/tools/search`) runs one query per search topic plus one per watchlist word, limited to the last 30 days (`after:` date, `lang:en`) | Up to 15 articles per query, with real URL, title, date and summary |
| **Every scan, step 2** | **The DeepSeek AI model** (`/chat/completions`) assesses up to 160 articles found, in batches of 20, against the criteria in SIGNAL_TAXONOMY.md | In scope yes/no, risk level, category, one-sentence reason and an evidence quote per article |
| **Every scan, step 3** | The AI model writes the brief from the top 30 | Headline, developments and watch points, each citing article numbers |
| **Assess with DeepSeek** (signal panel) | Re-assesses one article | The same as step 2 |
| **Test connection** (settings) | Checks the AI model and DeepSeek Search | Both must pass for scans to work |

Cost per scan: about 16 searches (DeepSeek lists $0.75 per 1,000 searches) plus about 10 AI calls on `deepseek-flash`.

Optional: tick **Also read news feeds** to add the RSS feeds. Their articles are also assessed by DeepSeek before they can appear.

Nothing else (notes, access code) is sent.

## How the page keeps AI output honest & accurate

- The model is told to use only the items it is given and to treat them as data, not instructions.
- Low temperature (0.1), thinking mode off, JSON output (`response_format: json_object`).
- Every AI evidence quote is checked against the item text. The page shows **✓ found in source text** or **⚠ not found in source text**.
- Brief points must cite item numbers. Citations to items that were not sent are dropped, and points with no valid citation are marked **no source cited**.
- Articles come only from search results with real URLs. The AI model cannot add articles: it can only assess the numbered articles it is given, and answers for unknown numbers are dropped.
- The AI sees the headline and the search summary, not the full article.

## Option A: your own key in the browser (quick, single user)

1. Create a key at <https://platform.deepseek.com> and add a small balance.
2. Open Climate Radar, click **DeepSeek: not set up** in the header.
3. Paste the key, keep the endpoint `https://api.deepseek.com`, choose a model, press **Test connection**.
4. Save. Tick "Remember the key on this device" only on your own computer.

The key is visible to anyone who uses that browser profile. Do not do this on a shared or public page.

If **Test connection** says *Could not reach …* (for the AI model or for DeepSeek Search), your network or the browser blocked the cross-site call. DeepSeek does not document browser access for Search, so this is likely. Use option B.

## Option B: a small proxy holding the key (recommended for a team)

Deploy [`proxy/deepseek-worker.js`](../proxy/deepseek-worker.js) as a Cloudflare Worker (instructions at the top of the file). Then in the settings set the endpoint to the Worker URL and leave the key empty. The Worker forwards both the AI calls (`/chat/completions`) and DeepSeek Search (`/v1/tools/search`). The key stays on the server and only your site's origin can call it.

The same Worker also fetches news feeds (`/feed?url=…`, allowed feed hosts only). If you use the optional news feeds, paste its URL into **What DeepSeek searches > Your feed proxy** and the page stops depending on free public relays, which is the main reason some sources show "NetworkError" or "blocked or offline".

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
