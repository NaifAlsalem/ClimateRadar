# Climate Radar: A dedicated Strategic Intelligence Platform

> **Private Repository** · Authorized access only · Please contact: Naif Alsalem

---

## Overview

**Climate Radar** is a browser-based strategic intelligence dashboard purpose-built for monitoring, analyzing, and reporting on global climate negotiation signals in real time. It surfaces risks, narrative shifts, and coalition opportunities relevant to Arab Group and Saudi negotiating positions across major international climate bodies.

The platform requires no server, no installation, and no build step as it runs entirely as a single self-contained HTML file with PIN-protected access.
Direct link to the platform: ## [▶ Open Climate Radar](https://naifalsalem.github.io/ClimateRadar/ClimateRadar.html)

<img width="1586" height="1013" alt="image" src="https://github.com/user-attachments/assets/d1d29b06-a227-430d-9f19-3dac64764c73" />

---

## Architecture

```
climate-radar/
├── ClimateRadar.html       # Main application (self-contained, PIN-protected)
├── index.html              # Redirects to ClimateRadar.html (keeps the GitHub Pages address working)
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

To change the PIN: generate the SHA-256 hash of your new code and replace the `HASH` value in `ClimateRadar.html`. Please contact me for guidance on how to setup a new personal PIN and/or APIs for the AI module. 

```bash
# Generate a new PIN hash (example: new PIN is "9999")
python3 -c "import hashlib; print(hashlib.sha256('9999'.encode()).hexdigest())"
```

---

## Deployment

**Local & straight up:** Download & open the `ClimateRadar.html` in any browser to get it launched. No server required.

**First time setup - clone the repository:**

Launch PowerShell or Command Prompt from your computer and then write these commands in it:

```
git clone https://github.com/NaifAlsalem/ClimateRadar.git
cd ClimateRadar
start ClimateRadar.html
```
Example: 

<img width="392" height="223" alt="Screenshot 2026-05-10 085932" src="https://github.com/user-attachments/assets/5bac257f-27fc-4f23-8644-2e7c9158315d" />






**GitHub Pages (private team):**
```
First time — clone the repository
git clone https://github.com/NaifAlsalem/ClimateRadar.git climate-radar

# Open the platform
cd climate-radar
start ClimateRadar.html

# To get the latest updates
git pull origin main
start ClimateRadar.html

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

## Signal (Intel) Sources

Signals are looked up by **DeepSeek Search**. These are fixed search topics for each taxonomy category (UNFCCC and COP negotiations, Arab Group positions, CBAM, fossil fuel phase-out, carbon pricing, climate finance, subsidy reform, coalitions, IPCC / IEA / UNEP reports, stranded assets, OPEC and methane rules), plus one search per watchlist word, for the last 30 days.

Optionally, the app can also read about 25 news feeds (Carbon Brief, Climate Home News, UN News, IISD ENB, Arab News and others). Their articles are assessed by DeepSeek like everything else.

## DeepSeek AI module

Climate Radar needs DeepSeek because without it a scan shows nothing. Each scan, DeepSeek Search finds the articles and the DeepSeek AI model assesses up to 160 of them against the criteria in [docs/SIGNAL_TAXONOMY.md](docs/SIGNAL_TAXONOMY.md) and writes a cited brief. Setup, costs and safeguards: [docs/DEEPSEEK_SETUP.md](docs/DEEPSEEK_SETUP.md).

---

## Official Decisions Database

The platform includes a searchable database of key UNFCCC decisions and IPCC reports accessible from the OFFICIAL DECISIONS tab. Each entry includes a direct link to the source page and a PDF download where available.

**UNFCCC decisions covered:** COP28 UAE Consensus, Loss and Damage Fund, COP27 Sharm Implementation Plan, COP26 Glasgow Pact, Article 6 Carbon Markets, Paris Agreement Articles 2 / 4 / 9, Global Stocktake Synthesis, COP29 NCQG.

**IPCC documents covered:** AR6 Synthesis, WG1 / WG2 / WG3, SR1.5, SRCCL, SROCC, AR7 status, Chapter 6 Energy Systems, Chapter 17 Just Transition.

---

## Confidentiality

This repository is **private**. All contents are intended for authorized team use only. Please keep it within the team.


![copyright](https://img.shields.io/badge/©_2026_Dr._Naif_Alsalem.-0057B7?style=flat&logoColor=white)
