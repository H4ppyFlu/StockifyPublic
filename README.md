# Stockify

A Python desktop tool for stock analysis: it fetches fundamentals and
price history from the [Alpha Vantage](https://www.alphavantage.co/)
API, caches the results locally, and renders matplotlib charts through
a Tkinter desktop UI (or via `ui/plotFunction.py` for a single cached
symbol from the CLI).

## Features

- Fetch and locally cache per-symbol fundamentals, earnings, balance
  sheet, weekly prices, splits, and income statement data.
- 9 plottable metrics (P/E, PEG, EPS, revenue, price-to-sales, YoY
  growth, split-adjusted price), overlaid across multiple selected
  symbols.
- Optional second metric on a dual y-axis in the same chart, for
  comparing two metrics of a single symbol side by side (e.g. P/E vs.
  revenue).
- Desktop Tkinter UI with an embedded, zoomable/pannable matplotlib
  chart.
- Optional in-app Claude chat assistant (backed by the Alpha Vantage
  MCP server) for ad hoc financial questions alongside your charts.

## Getting started

Requires Python 3.11.

```powershell
# Create and activate a virtual environment (Windows)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Set up your API keys (see below)
copy .env.example .env
```

### API keys

Stockify needs an Alpha Vantage API key. Copy `.env.example` to `.env`
and fill it in - `.env` is gitignored, and no key is ever hardcoded in
source:

| Variable | Required | Purpose |
|----------|----------|---------|
| `ALPHAVANTAGE_API_KEY` | Yes | All market data. Get a free key at [alphavantage.co](https://www.alphavantage.co/support/#api-key). |
| `ANTHROPIC_API_KEY` | No | Enables the in-app Claude chat panel. Without it the app runs normally, with the chat input disabled. |

Without `ALPHAVANTAGE_API_KEY` the app exits at startup with a
`RuntimeError` from `domain/config.py`.

The free Alpha Vantage tier allows 25 requests/day and 5/minute;
caching one new symbol costs 6 requests.

### Running

```powershell
# Run the desktop UI (primary entry point)
python Stockify.py

# Or plot a single already-cached symbol
python -m ui.plotFunction PFE
```

There is no formal build, lint, or test pipeline for this project.

## How it works

1. `Stockify.py` — the Tkinter desktop UI entry point. Builds the
   search/fetch/cached-symbol left panel, composes `ChartPanel` and
   `ChatPanel`, and runs fetches on a background thread so the UI
   stays responsive.
2. `ui/chartPanel.py` — `ChartPanel`: owns the embedded matplotlib
   figure/axes/toolbar, the zoom/range controls, and all plotting
   logic for the selected symbols and metric(s).
3. `ui/chatPanel.py` — `ChatPanel`: the optional in-app Claude chat
   panel, gated on `ANTHROPIC_API_KEY` via `domain/chatAssistant.py`.
4. `domain/seriesData.py` — pure metric-computation dispatch (no Tkinter):
   loads a symbol's cached data and computes the series for a given
   metric; used by `ChartPanel`.
5. `domain/collectDataAlphaV.py` — all Alpha Vantage HTTP calls (overview,
   earnings, balance sheet, weekly prices, splits, symbol search).
6. `domain/calculations.py` — shared metric logic (EPS, P/E, PEG, revenue,
   growth, split-adjusted prices, market cap), used by `seriesData.py`,
   `ui/plotFunction.py`, and `Stockify.py` (for market cap at fetch time).
7. `ui/plotFunction.py` — standalone CLI script; reads a single symbol's
   cached data and renders its P/E and EPS charts.
8. `domain/storage.py` — the file-based cache: `data/<SYMBOL>/*.json`.

Each cached symbol lives in its own folder:

| File | Content |
|------|---------|
| `overview.json` | Company metadata, shares outstanding |
| `earnings.json` | Annual + quarterly EPS |
| `balance_sheet.json` | Assets, liabilities, debt fields |
| `weekly_prices.json` | Weekly adjusted OHLCV price series |
| `market_cap.json` | Derived weekly market cap |
| `splits.json` | Stock split history |
| `income_statement.json` | Annual + quarterly revenue and income (optional) |

The first six files are required for a symbol to count as cached; the
income statement is fetched best-effort and only gates the
revenue-based metrics below.

## Available metrics

| Metric | Description |
|--------|--------------|
| `epsValsAnnual` | Reported annual EPS |
| `peQuart` | Quarterly P/E ratio, split-adjusted |
| `PEG` | Quarterly PEG ratio, split-adjusted |
| `priceAdj` | Split-adjusted weekly close price |
| `revenueAnnual` | Total revenue, annual |
| `revenueQuart` | Total revenue, quarterly |
| `priceToSales` | Quarterly market cap over trailing 4-quarter revenue |
| `epsGrowth` | Quarterly EPS, YoY growth % |
| `revenueGrowth` | Quarterly revenue, YoY growth % |

## Project structure

```
Stockify.py                  Desktop UI entry point (the only script at root)

ui/                          Tkinter presentation layer
  chartPanel.py              ChartPanel: matplotlib figure, zoom/range, plotting
  chatPanel.py               ChatPanel: optional in-app Claude chat panel
  plotFunction.py            Single-symbol CLI plot (python -m ui.plotFunction)

domain/                      Everything non-UI
  seriesData.py              Metric computation dispatch (pure, no Tkinter)
  calculations.py            Metric calculation logic
  collectDataAlphaV.py       Alpha Vantage API calls
  storage.py                 File-based JSON cache (owns DATA_ROOT)
  config.py                  Runtime configuration loading
  chatAssistant.py           Optional Claude chat integration

data/                        Per-symbol JSON cache (created at runtime)
```

## Tech stack

- **Python 3.11**
- **requests** — HTTP calls to the Alpha Vantage API
- **matplotlib** — charting, embedded in Tkinter via `FigureCanvasTkAgg`
- **tkinter** — desktop UI (stdlib)
- **Pillow** — image support for matplotlib backends
- **anthropic** — optional Claude-powered chat assistant

## Limitations

- No automated test suite yet.
- Alpha Vantage free tier: 25 requests/day, 5/minute — fetching new
  symbols is slow and rate-limited.
