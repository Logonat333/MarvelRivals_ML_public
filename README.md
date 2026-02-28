# MR-1: Match Parsing and ML Analytics for Marvel Rivals

MR-1 is an end-to-end analytics toolkit for **Marvel Rivals** match data.
It includes:
- a Selenium-based parser for collecting player match history from `rivalsmeta.com`;
- an ML pipeline that generates performance insights and recommendations;
- a Telegram bot interface for running parsing + analytics from chat.

## What the project does

Given a player nickname, the project can:
- collect match and player-level data;
- build analytical reports with ML modules;
- export a timestamped report package with CSV files and a Markdown summary.

Main analysis modules include:
- Match outcome classification;
- K/D/A regression;
- Anomaly detection (unusual matches);
- Hero synergy analysis (compositions);
- Ban impact analysis;
- Hero recommendations;
- Counter-pick analysis;
- Resource gap analysis (damage/healing/taken damage);
- Explainability artifacts (SHAP-based feature importance).

## Repository structure

```text
.
├── ML_MR_v1/
│   ├── parser/           # Web scraping and raw export to Excel
│   ├── ML/               # ML/analytics modules and report generation
│   ├── data/             # Local generated data (gitignored)
│   └── requirements.txt
├── telegram_bot.py       # Telegram interface for parser + ML pipeline
├── Dockerfile
└── README.md
```

## Quick start

### 1) Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2) Install dependencies

```bash
pip install -r ML_MR_v1/requirements.txt
pip install -r ML_MR_v1/ML/requirements.txt
```

### 3) Run parser only

```bash
python ML_MR_v1/parser/main.py
```

### 4) Run ML pipeline only

```bash
python ML_MR_v1/ML/main.py
```

### 5) Run Telegram bot

```bash
cp .env.example .env
# set TELEGRAM_TOKEN in .env
python telegram_bot.py
```

## Configuration

Environment variables:
- `TELEGRAM_TOKEN` (required for bot mode)
- `CHROMEDRIVER_PATH` (optional, defaults to `ML_MR_v1/chromedriver/chromedriver`)
- `DATA_DIR` (optional output directory for parser)

## Security and public repository checklist

Before publishing this repository, verify:
- no API keys/tokens are hardcoded;
- `.env` is not committed;
- generated local data is not committed (`ML_MR_v1/data/`, feedback exports, etc.);
- previously leaked tokens are revoked and rotated.

A hardcoded Telegram token was removed from `telegram_bot.py` in this version.
If that token was ever active, rotate it in BotFather before making the repo public.

## Limitations

- The parser depends on website structure from `rivalsmeta.com`; selectors may require updates when the website changes.
- Some analytics modules are computationally heavy and may need extra system packages.
- Chrome/Chromedriver compatibility must match your local environment.

## License

No license file is currently included. Add a `LICENSE` file before public release.
