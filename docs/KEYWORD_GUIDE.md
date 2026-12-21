# Keyword Watch System

## Overview

The Keyword Watch system scans every signal's title, summary, and topic tags for terms that we already define.
The goal is to surface connections across signals that a quick read of the headlines would miss, and to make sure nothing relevant to our priorities slips through during a high-volume scan.

---

## Recommended Keyword Sets

### High-Priority Threat Terms
```
phase-out
unabated fossil fuels
CBAM
carbon border
carbon tax
binding target
net zero mandate
fossil fuel subsidy
```

### Negotiation Track Terms
```
Article 6
GST
loss and damage
just transition
NDC
CBDR
historical responsibility
equity
```

### Saudi / Arab Strategic Terms
```
GCC
Arab Group
OPEC
Vision 2030
oil demand
petrochemicals
energy security
natural gas
```

### Institutional Monitoring
```
IPCC
UNFCCC
IEA
UNEP
G7
G20
COP31
COP30
World Bank
```

### Emerging Risk Terms
```
methane
flaring
OGMP
satellite monitoring
carbon market
voluntary carbon
REDD+
blue carbon
```

---

## How the Matching Works (V2.4)

A signal matches a watchlist word if the word appears in its **title** or **feed summary**.

Matching is case-insensitive and **whole-word**: "law" does not match "flaw", and "carbon" matches "carbon tax" but not "carbonated". For a broader catch, add the variants you care about (for example "carbon market" and "carbon markets").

---

## Tips

Add a word in the **Watchlist** box on the left and press Enter. Click a word to remove it. Results update instantly, before or after a scan, and each word shows its match count. "Show only these" (or "Watchlist matches only" in the Signals tab) filters the feed.

- **Combine broad + specific:** "methane" and "OGMP" together catch general and framework-specific coverage.
- **Use institution names:** "IEA", "UNEP", "World Bank".
- **Policy codes:** "Article 6", "CBAM", "GST" are precise and worth keeping during negotiation cycles.
- **Avoid single generic words** like "gas" or "oil"; use "natural gas", "oil demand", "fossil fuel".
- With **Google News searches** switched on, every watchlist word also gets its own news search on the next scan, so the watchlist widens what is collected.

---

## Exporting

Tick "Watchlist matches only", then **Export PDF**: the report contains exactly the signals shown.
