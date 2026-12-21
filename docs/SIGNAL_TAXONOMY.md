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

Each signal shows the publication date given by its feed, or "Date unknown" if the feed gave none. The Signals tab filters by the last 7, 30 or 90 days, or any date.

---

## Where signals come from

Signals are no longer typed into `index.html`. Every scan collects them live from the sources switched on under **Sources**. To add a source, add an entry to `SOURCE_GROUPS` in `index.html` (and to `FEED_HOSTS` in `proxy/deepseek-worker.js` if you use the proxy).

---

## How the live scan applies this taxonomy (V2.4)

**Scope.** Only climate policy, UNFCCC / IPCC negotiations, climate narrative, climate finance, alliances, and Saudi / Arab Group strategic positioning in climate fora are in scope. Security, military or terrorism events (for example drone or missile attacks on oil facilities), accidents, oil and gas price moves and general business news are **out of scope**. They are hidden by default (a "Show out of scope" toggle brings them back) unless the article itself describes a direct climate-policy or negotiation consequence.

**DeepSeek AI module.** It receives the High / Medium / Low definitions and the six categories above, word for word in spirit, and must give a reason and an exact quote from the article. It applies the criteria; it does not set them.

**Coded keyword rules (fallback when AI is not used).**
- High: phase-out, transition away, unabated, binding target, CBAM, carbon border, carbon tax, net zero mandate, fossil fuel subsidy
- Medium: proposal, draft, consultation, negotiating text, pledge, NCQG, loss and damage, Article 6, methane, flaring, OGMP, carbon market, just transition
- Low: opportunity, partnership, cooperation, green hydrogen, blue carbon, Vision 2030, on track, historical responsibility, CBDR
- No match: **Unrated** (never defaulted to Medium)

Bare "oil" and "gas" are not used as topic words, following the Keyword Guide.
