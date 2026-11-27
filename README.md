# SENTINEL: the trend-filtered 80/20 portfolio, as a mission console

A futuristic version of our interactive backtest app for **2270 Financial Modeling (Nova SBE)**.
The original, plain version stays online and unchanged:

- **Original app:** https://fm-trend-strategy.streamlit.app/
- **Original code:** https://github.com/80097-nova/fm-trend-strategy
- **This app:** _add the link after deploying_
- **This code:** _add the link after creating the repo_

Same data, same rules and same calculations as the original app and the notebook submitted with our
prospectus. `core.py` and `data/` are exact copies of the original app's files, so with the default
settings both apps show the same numbers.

## The strategy in one paragraph

A global portfolio of five ETFs with base weights SPY 50%, EFA 20%, EEM 10%, IEF 10% and GLD 10%
(80% equities, 20% bonds and gold), rebalanced monthly. Each month every ETF gets a trend score
from its past returns over several horizons; it keeps that share of its base weight and the rest
is held in 3-month US T-bills. Benchmarks: the same five ETFs at fixed weights (static 80/20) and SPY.

## What is inside

| Page | What it shows |
| --- | --- |
| **Command** | Headline numbers, growth of 1 against both benchmarks with crisis bands, the full table of performance measures, a short auto-written briefing, and a rotating hologram globe of where the money sits |
| **Time Machine** | A month-by-month replay of the 20 years: value of 1, what the portfolio holds and each ETF's trend score, with famous market events flagged |
| **Trend Scanner** | The signal matrix for any month (trailing returns over 1, 3, 6 and 12 months), invested-share gauge, radar of trend scores, heatmap of every score and the allocation stream |
| **Strategy Lab** | All 15 combinations of horizons at five cost levels: 3D strategy universe, Sharpe heatmap, a 3D robustness terrain (start year × cost) and the break-even cost |
| **Future Sim** | Monte Carlo simulation (block bootstrap of the window's months, or the normal model from Lecture 5): fan chart, distribution of outcomes, chance of loss |
| **Risk Radar** | Underwater chart, crisis stress test (2008, 2011, 2015-16, 2020, 2022), rolling 36-month Sharpe, volatility and beta, and a calendar of every monthly return |
| **System** | Data sources, the exact rule, the checks that run on every change, instruments, CSV export, links and use of AI |

Controls (left panel, shared by every page): trend filter (full score, 12-month only, off), horizons,
transaction cost (0 to 100 bps), start of the evaluation window, and the benchmark for alpha, beta and
information ratio. **Reset to defaults** brings back the settings of the notebook's main table.

Screens marked **APP ONLY** are extra explorations built on the same engine. They are not part of the
prospectus and do not change any of its numbers.

## Files

| File | What it is |
| --- | --- |
| `app.py` | Entry point: reads the controls and computes the shared results (same lines as the original app) |
| `core.py` | The notebook's calculations, **identical** to the original app's `core.py` |
| `lab.py` | The extra "app only" analyses (strategy lab, Monte Carlo, crisis windows, rolling statistics, briefing) |
| `views.py` | The seven pages |
| `ui.py` | The design: colours, cards, chart builders |
| `assets/` | `style.css` (the look), `globe.html` (the hologram globe), `land_points.json` (dots of the world map) |
| `.streamlit/config.toml` | The dark theme and fonts (colours only, no numbers) |
| `data/` | Backup copy of the notebook's data, used only if the live download fails |
| `requirements.txt` | Packages and versions |

## When persons 4 and 5 deliver their functions

Replace the two STAND-IN functions in `core.py` (`make_weights` and `perf_metrics`) **in both apps**,
then set `STAND_INS = False` at the top of `app.py` in both apps. Everything in this app, including the
extra pages, follows automatically.

## Deploy on Streamlit Community Cloud

1. On GitHub, create a new **public** repository (for example `fm-trend-sentinel`).
2. Click **uploading an existing file** and drag in everything from this folder, including the hidden
   `.streamlit` folder (on a Mac, press Cmd + Shift + . in Finder to see it). Commit.
3. Check that `.streamlit/config.toml` is in the repo. If it is missing, use **Add file → Create new file**,
   type `.streamlit/config.toml` as the name and paste the file's contents.
4. On https://share.streamlit.io click **Create app**, pick the repo, branch `main`, main file `app.py`.
   Under **Advanced settings** choose Python 3.14 (same as the original app), then deploy.
5. Paste the new links into `REPO_URL` and `APP_URL` at the top of `app.py` and into this README.

## Run it on your own computer

```bash
pip install -r requirements.txt
streamlit run app.py
```

Tested with Python 3.13 and the versions in `requirements.txt` (pandas 3 needs Python 3.11 or later).

## Data

- Monthly prices of SPY, EFA, EEM, IEF and GLD from Yahoo Finance through `yfinance`, adjusted for
  dividends and splits. Dec 2004 to Dec 2025; 2005 only starts the 12-month signal.
- The 3-month T-bill rate (TB3MS) from FRED's public CSV, converted to a monthly return.
- If Yahoo Finance or FRED cannot be reached, the app uses `data/prices.csv` and `data/rf.csv`
  (exports of the same data from the notebook) and says so on every page.
- The globe's land dots were generated from Natural Earth (public domain) via the `world-atlas`
  package (ISC licence). The globe needs no internet connection.

## Use of AI

Built with AI coding assistance (Claude). We checked the output by comparing the default results with
the notebook and the original app, by running the notebook's own engine tests inside the app (see the
System page), and by running every page under several settings.

For education only. Past performance does not predict future returns. This is not investment advice.
