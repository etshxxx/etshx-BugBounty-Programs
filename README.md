# etshx-BugBounty-Programs

> **Professional, Deep-Searching Bug Bounty Program Aggregator**

A high-performance, asynchronous command-line tool designed for **professional bug bounty hunters**, **penetration testers**, and **security researchers**. It aggregates, filters, and exports bug bounty programs across **HackerOne**, **Bugcrowd**, **Intigriti**, **YesWeHack**, and **external / independent** platforms — with deep filtering by program type, industry category, bounty range, and keyword.

---

## Features

- **Multi-Platform Aggregation**
  - HackerOne
  - Bugcrowd
  - Intigriti
  - YesWeHack
  - External & Independent Programs (via ProjectDiscovery Chaos dataset)

- **Deep Program Filtering**
  - **By Platform**: Choose one or more platforms to query.
  - **By Type**: Bug Bounty, Vulnerability Disclosure Program (VDP), or Both.
  - **By Industry Category**: SaaS, FinTech, Healthcare, Education, Government, eCommerce, Social Media, Gaming, Travel, Crypto, IoT, Automotive, Telecommunications, Energy, and more.
  - **By Bounty Range**: Filter programs with minimum or maximum bounty thresholds (USD).
  - **By Keyword**: Quick name-based search across all programs.
  - **By Status**: Focus only on open programs, or include paused/closed ones.

- **Rich Data Model**
  - Program name, URL, type, status, and platform.
  - Reward ranges (min/max bounty).
  - Structured scope (in-scope and out-of-scope targets with instructions).
  - Safe-harbor policy indicators.
  - Response efficiency and launch dates where available.

- **Google Dork Generator**
  - Instantly generate **professional, expert-curated Google dorks** for any target domain.
  - Categories include:
    - Exposed Admin Panels
    - Sensitive Files (env, config, backups)
    - API Endpoints & Swagger
    - Subdomain Enumeration
    - Juicy Information / Directory Listings
    - Cloud Buckets (S3, Azure Blob, GCS)
    - Third-Party Exposure (GitHub, Pastebin)
    - Error Messages & Stack Traces
    - IDOR / XSS / LFI Parameters

- **Async & High Performance**
  - Built on **asyncio** + **httpx** with HTTP/2 support.
  - Semaphore-controlled concurrent requests.
  - Automatic retry with exponential backoff on rate limits.
  - Optional proxy support for anonymized reconnaissance.

- **Professional CLI Experience**
  - Beautiful terminal output powered by **Rich**.
  - JSON export for downstream automation (nuclei, recon pipelines, etc.).
  - Extensive help and filter listing commands.

---

## Installation

### From Source (Recommended for Developers)

```bash
git clone https://github.com/etshx/etshx-BugBounty-Programs.git
cd etshx-BugBounty-Programs
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### Requirements

- Python 3.9+
- Internet connection (data fetched from live mirrors and APIs)

---

## Usage

### List Available Filters

```bash
etshx-bugbounty list-filters
```

### Search Programs

**All open programs across all platforms:**
```bash
etshx-bugbounty search
```

**Only HackerOne and Bugcrowd bug bounty programs:**
```bash
etshx-bugbounty search --platform hackerone --platform bugcrowd --type bug_bounty
```

**Filter by category and minimum bounty:**
```bash
etshx-bugbounty search --category fintech --category crypto --min-bounty 1000
```

**Keyword search and JSON export:**
```bash
etshx-bugbounty search --keyword "tesla" --output tesla_programs.json
```

**Include closed/paused programs and use a proxy:**
```bash
etshx-bugbounty search --all-status --proxy http://127.0.0.1:8080
```

### Generate Google Dorks

**Full dork suite for a target:**
```bash
etshx-bugbounty dorks example.com --output example_dorks.json
```

**Specific dork categories only:**
```bash
etshx-bugbounty dorks example.com --category exposed_panels --category sensitive_files
```

---

## Command Reference

```
Usage: etshx-bugbounty [OPTIONS] COMMAND [ARGS]...

Commands:
  search        Deep-search bug bounty programs across platforms.
  dorks         Generate Google dorks for bug bounty reconnaissance.
  list-filters  Show available platform/type/category choices.
```

### Search Options

| Option | Short | Description |
|--------|-------|-------------|
| `--platform` | `-p` | Platform filter (repeatable) |
| `--type` | `-t` | Program type: `bug_bounty`, `vdp`, `both` |
| `--category` | `-c` | Industry category (repeatable) |
| `--min-bounty` | — | Minimum bounty in USD |
| `--max-bounty` | — | Maximum bounty in USD |
| `--keyword` | `-k` | Keyword filter on program name |
| `--all-status` | — | Include paused/closed programs |
| `--output` | `-o` | Write JSON results to file |
| `--proxy` | — | HTTP/S proxy URL |

---

## Data Sources

| Platform | Source |
|----------|--------|
| HackerOne | `arkadiyt/bounty-targets-data` — HackerOne JSON mirror |
| Bugcrowd | `arkadiyt/bounty-targets-data` — Bugcrowd JSON mirror |
| Intigriti | `arkadiyt/bounty-targets-data` — Intigriti JSON mirror |
| YesWeHack | `arkadiyt/bounty-targets-data` — YesWeHack JSON mirror |
| External | `chaos-data.projectdiscovery.io` — Daily updated index |

These authoritative community mirrors are updated daily and provide comprehensive, structured program data without requiring authentication tokens.

---

## Architecture Overview

```
etshx_bugbounty/
├── cli.py               # Rich Typer CLI interface
├── engine.py            # Async aggregation engine
├── models.py            # Pydantic data models (Program, Scope, Rewards)
├── platforms/
│   ├── hackerone.py     # HackerOne fetcher
│   ├── bugcrowd.py      # Bugcrowd fetcher
│   ├── intigriti.py     # Intigriti fetcher
│   ├── yeswehack.py     # YesWeHack fetcher
│   ├── external.py      # External / independent fetcher
│   └── dorks.py         # Google dork generator library
└── utils/
    └── session.py       # Async HTTP session with retries
```

---

## Contributing

Contributions are welcome. Please follow existing code style and run `python -m py_compile` on all modules before submitting.

1. Fork the repository.
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -am 'Add new feature'`
4. Push to the branch: `git push origin feature/your-feature`
5. Open a Pull Request.

---

## License

This project is licensed under the **MIT License**.

---

## Author

**etshx** — Created for the bug bounty community.

> If this tool saves you time, please consider giving it a star on GitHub and sharing it with fellow researchers.

---

## Acknowledgments

- [arkadiyt/bounty-targets-data](https://github.com/arkadiyt/bounty-targets-data) for maintaining excellent public program mirrors.
- [ProjectDiscovery](https://projectdiscovery.io) for the Chaos external program dataset.
- The broader bug bounty community for continuous inspiration.
