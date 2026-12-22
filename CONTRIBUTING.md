# Contributing to Climate Radar

This is a private project. Contributions are limited to authorized team members.
> Please contact Naif Alsalem for contribution and/or collberation. 

---

## Adding or Changing Sources

Signals are looked up live by DeepSeek Search on each scan, so they are not typed into `ClimateRadar.html`.

**To change what is searched:** edit the `SEARCH_TOPICS` list in `ClimateRadar.html` (one `{cat:'…',q:'…'}` per search; `cat` is a taxonomy category). Run a scan and check it under "Searches answered".

**To add an optional news feed:**
1. Find the source's RSS feed URL and confirm it returns current articles
2. In `ClimateRadar.html`, add `{name:'…',url:'…'}` to the right group in `SOURCE_GROUPS`
3. If you use the proxy, add the site's domain to `FEED_HOSTS` in `proxy/deepseek-worker.js`
4. Tick "Also read news feeds", run a scan and check the feed under "Searches and feeds answered"
5. Update `CHANGELOG.md`

## Changing Risk Criteria

Risk criteria are defined in `docs/SIGNAL_TAXONOMY.md`. If you change them, update both places in `ClimateRadar.html` so they stay consistent:
- the DeepSeek instructions in `aiTriage`
- the keyword lists `HIGH_TERMS`, `MEDIUM_TERMS`, `LOW_TERMS`, `OUT_OF_SCOPE_TERMS` and `POLICY_ANCHORS`

(The previous "Adding New Signals" steps for V2.1 are kept in `archive/v2.1/CONTRIBUTING.md`.)

---

## Updating the PIN

1. Decide on a new PIN
2. Generate the hash: `python3 -c "import hashlib; print(hashlib.sha256('NEWPIN'.encode()).hexdigest())"`
3. Replace the `HASH` value in `ClimateRadar.html`
4. Distribute the new PIN via secure channel to team members
5. Do NOT commit the PIN in plaintext anywhere

---

## Code Style

- Single file: all code and styles stay in `ClimateRadar.html`
- Colours come from the CSS variables at the top, so light and dark themes both work
- React state kept flat where possible
- Comments in English

---

## Reporting Issues

Contact Dr. Naif Alsalem directly for any access issues, broken links, or feature requests.
