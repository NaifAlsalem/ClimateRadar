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

## How the live scan applies this taxonomy (V2.4)

**Scope.** Only climate policy, UNFCCC / IPCC negotiations, climate narrative, climate finance, alliances, and Saudi / Arab Group strategic positioning in climate fora are in scope. Security, military or terrorism events (for example drone or missile attacks on oil facilities), accidents, oil and gas price moves and general business news are **out of scope**. They are hidden by default (a "Show out of scope" toggle brings them back) unless the article itself describes a direct climate-policy or negotiation consequence.

**DeepSeek Search.** Each scan searches for each category with fixed queries written into the code (for example "CBAM carbon border adjustment mechanism" for Policy, "Arab Group Saudi Arabia climate negotiations position" for Negotiation), plus one query per watchlist word, for the last 30 days.

**DeepSeek AI module.** It receives the High / Medium / Low definitions and the six categories above and must give a reason and an exact quote from the article. It applies the criteria; it does not set them. Every signal shown was assessed this way: there is no keyword fallback, and the page shows nothing when DeepSeek is not connected.

The coded keyword lists in `ClimateRadar.html` are no longer used for risk levels. They only suggest a category when the AI gives none.

