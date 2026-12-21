# Climate Radar: A dedicated Strategic Intelligence Platform

> **Private Repository** · Authorized access only · Please contact: Naif Alsalem

---

## Overview

**Climate Radar** is a browser-based strategic intelligence dashboard purpose-built for monitoring, analyzing, and reporting on global climate negotiation signals in real time. It surfaces risks, narrative shifts, and coalition opportunities relevant to Arab Group and Saudi negotiating positions across major international climate bodies.

The platform requires no server, no installation, and no build step as it runs entirely as a single self-contained HTML file with PIN-protected access.
<img width="1913" height="854" alt="image" src="https://github.com/user-attachments/assets/cc1972ab-c421-433f-bd7f-245c8b946b9f" />


---

## Architecture

```
climate-radar/
├── index.html              # Main application (self-contained, PIN-protected)
├── proxy/
│   └── deepseek-worker.js  # Optional Cloudflare Worker: DeepSeek key + feed proxy
├── docs/
│   ├── USER_GUIDE.md       # End-user operational guide
│   ├── SIGNAL_TAXONOMY.md  # Risk levels, categories and scope
│   ├── KEYWORD_GUIDE.md    # Watchlist and keyword guidance
│   ├── ARCHITECTURE.md     # Technical design, scan pipeline, external services
│   ├── DEEPSEEK_SETUP.md   # AI module and proxy setup
│   └── PLATFORM_OPTIONS.md # Options beyond a single HTML file
├── data/
│   └── keyword_watchlist.json  # Reference list of recommended watchlist words (not read by the page)
├── assets/
│   └── README.md           # Asset management notes
├── archive/                # Outdated files kept for reference (see archive/README.md)
│   ├── v2.1/               # Previous index.html, README, CHANGELOG and docs
│   ├── scripts/            # export_report.py, validate_links.py
│   ├── config/             # radar_config.json
│   └── data/               # signal_template.json
├── CHANGELOG.md            # Every change in the repo
├── CONTRIBUTING.md         # How to contribute
└── .gitignore              # Keeps unnecessary, sensitive or generated files out of GitHub
```

---

## Features

| Feature | Description |
|---|---|
| Live Radar Display | Animated radar with blips representing active signals, color-coded by risk level |
| Threat Matrix | Real-time count of High / Medium / Low risk signals |
| Theme mentions | Counts of key climate themes compared with the previous scan |
| Keyword Watch | User-defined keyword scanning across all signal sources |
| DeepSeek AI | Optional AI check of signals and an AI brief with source citations and evidence checks (see docs/DEEPSEEK_SETUP.md) |
| Source health | Shows which feeds responded and how many items were kept, de-duplicated or dropped |
| PDF Export | One-click export of current filtered signals as a classified report |
| Live Scan | Fetches real-time signals from monitored climate sources with each scan run, updating the radar, signal feed, and counters with live data |
| Access code | SHA-256 hashed access code with session persistence (a convenience gate, not real security, since the code runs in the browser) |
| Official Decisions | Searchable database of UNFCCC decisions and IPCC reports with direct links to source pages and PDF downloads |
| Mobile Friendly | Fully responsive layout tested on Chrome for iPhone |


---

## Access

The platform is PIN-protected. Access credentials are distributed to authorized team members only via secure channel.

To change the PIN: generate the SHA-256 hash of your new code and replace the `HASH` value in `index.html`.

```bash
# Generate a new PIN hash (example: new PIN is "9999")
python3 -c "import hashlib; print(hashlib.sha256('9999'.encode()).hexdigest())"
```

---

## Deployment

**Local & straight up:** Download & open the `index.html` in any browser to get it launched. No server required.

**First time setup - clone the repository:**

Launch PowerShell or Command Prompt from your computer and then write these commands in it:

```
git clone https://github.com/NaifAlsalem/ClimateRadar.git
cd ClimateRadar
start index.html
```
Example: 
<img width="392" height="223" alt="Screenshot 2026-05-10 085932" src="https://github.com/user-attachments/assets/5bac257f-27fc-4f23-8644-2e7c9158315d" />






**GitHub Pages (private team):**
```
First time — clone the repository
git clone https://github.com/NaifAlsalem/ClimateRadar.git climate-radar

# Open the platform
cd climate-radar
start index.html

# To get the latest updates
git pull origin main
start index.html

# To start fresh — delete and reclone
cd ~
rm -rf climate-radar
git clone https://github.com/NaifAlsalem/ClimateRadar.git climate-radar
```



**Using Git Bash**


```
cd climateRadar
git clone https://github.com/NaifAlsalem/ClimateRadar
npx serve .
```
The local/network ID will be created and copied to to your clipboard. Go to the browser and paste it to get the platform launched. See the example below.
Example: 

<img width="887" height="443" alt="GitBash_snippet" src="https://github.com/user-attachments/assets/287efcec-e51b-4258-98c9-ef73fd7d111d" />




**Requirements:** Chrome 90+, Firefox 88+, Edge 90+, Safari 14+

---

## Signal Sources

Sources are grouped and can be switched on or off in the app.

- **Climate news:** Carbon Brief, Climate Home News, Guardian Climate, BBC Science & Environment, Yale E360, Inside Climate News, Grist, Mongabay, DeSmog, CleanTechnica, E&E News
- **UN and negotiations:** UN News Climate, IISD Earth Negotiations Bulletin
- **Oil, gas and energy markets:** OilPrice.com, Rigzone
- **Gulf and Middle East:** Arab News, The National (UAE), Al Jazeera
- **Google News searches:** UNFCCC / COP, CBAM, fossil fuel transition, IPCC, Saudi / GCC climate, OPEC and climate policy, methane rules, plus one search per watchlist word

Feeds are read through your own proxy if configured (see [docs/DEEPSEEK_SETUP.md](docs/DEEPSEEK_SETUP.md)), otherwise through free public relays.

## DeepSeek AI module

Each scan can send up to 120 recent relevant articles to DeepSeek, which applies the criteria in [docs/SIGNAL_TAXONOMY.md](docs/SIGNAL_TAXONOMY.md) and writes a cited brief. Setup, costs and safeguards: [docs/DEEPSEEK_SETUP.md](docs/DEEPSEEK_SETUP.md).

---

## Official Decisions Database

The platform includes a searchable database of key UNFCCC decisions and IPCC reports accessible from the OFFICIAL DECISIONS tab. Each entry includes a direct link to the source page and a PDF download where available.

**UNFCCC decisions covered:** COP28 UAE Consensus, Loss and Damage Fund, COP27 Sharm Implementation Plan, COP26 Glasgow Pact, Article 6 Carbon Markets, Paris Agreement Articles 2 / 4 / 9, Global Stocktake Synthesis, COP29 NCQG.

**IPCC documents covered:** AR6 Synthesis, WG1 / WG2 / WG3, SR1.5, SRCCL, SROCC, AR7 status, Chapter 6 Energy Systems, Chapter 17 Just Transition.

---

## Moving beyond one HTML file

See [docs/PLATFORM_OPTIONS.md](docs/PLATFORM_OPTIONS.md) for options (proxy, full web app, daily digest, desktop, Microsoft 365) and a recommendation.

---

## Roadmap

- [ ] Live API integration (UNFCCC, IEA public feeds)
- [ ] Arabic language interface toggle
- [ ] Multi-user access with role levels (we will need to have our own private server)
- [ ] Automated weekly digest PDF via cron
- [ ] Signal annotation and team notes
- [ ] Historical signal archive viewer

---

## Confidentiality

This repository is **private**. All contents are intended for authorized team use only. Please keep it within the team.


![copyright](https://img.shields.io/badge/©_2026_Dr._Naif_Alsalem.-0057B7?style=flat&logoColor=white)
