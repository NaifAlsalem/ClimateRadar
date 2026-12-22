# Signal Taxonomy & Risk Classification

## Signal Categories

| Category | Description | Example Sources |
|---|---|---|
| **Narrative** | Language shifts in major reports that could reframe global climate discourse | IPCC reports, IEA scenarios, UNEP assessments |
| **Policy** | Regulatory developments with direct trade or compliance implications | EU CBAM, carbon market rules, national legislation |
| **Negotiation** | Texts, drafts, or leaks from formal UNFCCC negotiation tracks | GST outcomes, COP agendas, SB session notes |
| **Finance** | Climate finance pledges, fund governance, MDB commitments | G7 communiqués, Loss & Damage fund, GCF decisions |
| **Alliance** | Bloc formations, coalition positions, joint declarations | AU declarations, Arab Group statements, LMDC positions |
| **Strategic** | Assessments relevant to Saudi/Arab strategic positioning | Vision 2030 reviews, OPEC+ context, bilateral analyses |

---

## Risk Level Definitions

### 🔴 HIGH
Signals that pose an **immediate or near-term strategic threat** to Saudi / Arab Group negotiating positions or economic interests. Requires active response, counter-narrative preparation, or diplomatic escalation.

**Criteria:**
- Binding or near-binding language in major international texts
- Policy with direct trade/fiscal impact (e.g., CBAM expansion)
- Narrative shifts that could reduce negotiating space
- Coalition formations that isolate Arab positions

### 🟡 MEDIUM
Signals that represent **developing threats or opportunities** requiring monitoring and preparation. No immediate action required but strategic awareness is essential.

**Criteria:**
- Policy proposals at early consultation stage
- Narrative trends with upward trajectory
- Finance mechanisms under design
- Potential alliance opportunities

### 🟢 LOW
Signals that are **informational or favorable** to current positions. May represent coalition-building opportunities or positive narrative leverage.

**Criteria:**
- Third-party validations of Saudi sustainability commitments
- Alliance positions aligned with Arab Group
- Policy developments with neutral or positive impact

---

## Dates

Each signal shows the publication date returned by DeepSeek Search (or by the news feed, if the optional feeds are on), or "Date unknown" if none was given. Articles older than 30 days are dropped. The Signals tab filters by the last 7, 30 or 90 days, or any date.

---

## Where signals come from

Signals are not stored in the page or in this repository. Every scan looks them up live with **DeepSeek Search**, which searches the web and returns real articles with their links.

- **The search topics** are fixed in `ClimateRadar.html`, in the `SEARCH_TOPICS` list: 13 searches, at least one per category above. Each watchlist word adds one more search. In the app, open **What DeepSeek searches** in the left panel to see the full list.
- **Optional news feeds:** ticking **Also read news feeds** in the same panel adds about 25 RSS feeds (the `SOURCE_GROUPS` list in `ClimateRadar.html`). This is off by default.
- Every article, from either route, is assessed by the DeepSeek AI module before it can appear. Without DeepSeek nothing is shown.

To change what is searched, edit `SEARCH_TOPICS` in `ClimateRadar.html`.

---

## How DeepSeek assesses each article.** 

The risk levels and categories are defined in this document and written into the code. DeepSeek does not create them. For each article found, DeepSeek:

1. Decides whether the article is in scope.
2. Assigns a risk level (High, Medium or Low) using the definitions above.
3. Assigns one of the six categories above.
4. Gives a one-sentence reason and a quote from the article summary to support it.

The page then checks that the quote really appears in the title or summary, and flags it if it does not.

**If DeepSeek is not connected,** the page shows no signals. Risk levels are never assigned by keyword matching.

**If DeepSeek does not return a category,** the page suggests one from the keyword lists in `ClimateRadar.html`. This is the only use of those lists in rating a signal, and it does not affect the risk level.

