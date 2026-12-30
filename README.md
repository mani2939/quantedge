# QuantEdge · v0.2

Daily research for stocks and ETFs. The Next.js workspace uses a FastAPI backend. The original standalone CSV lab remains available separately.

## Run the new workspace

Use Python 3.12+ and Node.js 22+. From the repository root in Terminal 1, run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python -m uvicorn api:app --host 127.0.0.1 --port 8766
```

From the repository root in Terminal 2, run

```sh
cd web
npm install
npm run build
npm start
```

Visit [the workspace](http://127.0.0.1:3000). For development use `npm run dev` in place of the build and start commands. Keep both services on loopback. There is no public authentication layer.

### Try it

1. Open Overview in Synthetic demo and move across the candles. Demo ranges and volume are fabricated.
2. Open Watchlist and star a symbol from the curated US/UK list. Stars persist across restarts.
3. For actual prices, set TWELVE_DATA_API_KEY in the Python process environment before starting uvicorn. In macOS zsh use the following to enter a key without saving it in command history.

```sh
read -rs 'TWELVE_DATA_API_KEY?Twelve Data key: '
export TWELVE_DATA_API_KEY
```

4. Refresh watchlist to request up to 1,250 daily bars per symbol from [Twelve Data](https://twelvedata.com/docs). Each symbol uses provider quota. Check plan coverage, particularly LSE. The scanner omits today's exchange-local bar even after the close. Verify the displayed date and quote units before interpreting any result. Failures preserve prior snapshots. The app never substitutes demo bars for missing provider data.
5. Select Backtest to change the two moving average lengths and execution costs. The chart shows the selected trailing window, while metrics cover the full eligible series. Scan log retains the first 10/40 signal for each symbol and date independently of backtest settings.

### Daily scans

In a shell with the key exported and virtual environment activated, run `python market.py` once or leave `python daily.py` running. The latter scans at 05:00 Europe/London on weekdays, or immediately on startup after that time. It requires an awake computer. Restarting it can consume additional quota. It does not catch up missed days or retry failed symbols until the next run. No scheduler is installed automatically.

The local database defaults to ~/.quantedge/market.sqlite. Override QE_DB to use another path. Watchlist removal hides cached prices and scans without deleting them. No key is stored by the app. SMA signals are mechanical, with no ML forecasts or live trading. The scanner has no exchange holiday calendar or automatic stale-data filter. Sector tiles are simple means of visible daily returns, potentially across different dates.

## Original CSV lab

With Python 3.11 or newer installed, run the following in Terminal.

```sh
git clone https://github.com/mani2939/quantedge.git
cd quantedge
python3 -m unittest -v
python3 app.py
```

Open [the dashboard](http://127.0.0.1:8765). Stop with Ctrl+C. Keep the server local.

Select JPM in the scanner, open Backtest, then change the moving average periods and rerun. To test the journal, select any Long row and save the signal. A Long label means the fast average exceeds the slow one. The scanner sorts by daily price change. These are mechanical observations, with no AI probabilities or live orders.

## Import daily data

Use a UTF-8 CSV under 5 MB. Provide at least 41 sessions per symbol with default settings. Example of the format only

```csv
Date,Symbol,Type,Sector,Open,Close
2025-01-02,ABC,Stocks,Energy,103,104
2025-01-02,XYZ,ETFs,Broad market,50,51
```

Use consistent split-adjusted prices and complete exchange sessions. Each symbol is tested independently in its quoted currency. Imported rows stay in memory until refresh. Journal entries persist in this browser's local storage. Load the same history with five more sessions to recalculate a saved signal's five-session return. Matching uses source type, ticker, signal date and closing price. Maintain the same price basis and SMA settings. Results are recalculated, not immutable records.

The backtest uses 10,000 starting units, full allocation, fractional shares, next-open execution and a fixed cost on each side. The journal uses a separate fixed horizon. The benchmark excludes fees. No dividends, FX, tax, liquidity constraints, missing-session detection or portfolio simulation yet.

## Build checklist

Update this list with each milestone. Check items only after implementation and record outstanding validation separately.

### 01 · Local research prototype

- [x] Python scan endpoint and synthetic demo universe
- [x] CSV validation and stock / ETF filters
- [x] Interactive closing price and moving average charts
- [x] Configurable crossover backtest, costs, trade log, drawdown and gross benchmark
- [x] Browser-local signal journal and five-session evaluation
- [x] Five Python engine tests
- [ ] Original CSV lab browser and journal reimport verification

### 02 · Market data and analytics

- [x] FastAPI routes and Next.js research workspace, local production frontend build
- [x] Searchable 17-symbol US/UK catalogue, watchlists and SQLite persistence
- [x] Twelve Data daily adapter, validation and cached data fallback with fixture tests
- [x] Daily candlesticks, volume, Bollinger bands, Wilder RSI and ATR, MACD
- [x] Sector heatmap, strategy configuration and equity curves
- [x] On-demand scans, opt-in weekday scheduler and deduplicated scan log
- [x] GitHub Actions test and build workflow defined
- [x] GitHub CI passed Python HTTP tests and frontend production build
- [ ] Verify live US/UK feeds with provider credentials
- [x] Verify v0.2 HTTP integration, charts, ETF filtering, backtests and watchlist persistence in [desktop and mobile Chrome CI](https://github.com/mani2939/quantedge/actions/runs/52651303654)
- [ ] Bring CSV import and journal into the new workspace


- [ ] Choose licensed US and UK history providers, check corporate actions and historical membership
- [ ] Store versioned prices in Parquet with DuckDB and exchange calendars
- [ ] Add exchange-aware data freshness checks
- [x] Add automated browser tests
- [ ] Add PostgreSQL persistence, migrations and Docker

### 03 · Research and paper trading

- [ ] Versioned strategy builder and reproducible run history
- [ ] Multi-asset portfolio, GBP conversion, position sizing and exposure limits
- [ ] Walk-forward validation, holdout tests and simulated fills
- [ ] Immutable recommendation snapshots and independently scored outcomes
- [ ] Paper portfolio and daily research alerts

### 04 · Machine learning

- [ ] Point-in-time features and time-separated labels
- [ ] Baseline classifier and gradient boosted challenger
- [ ] Calibration, net returns, drift checks and model registry

### 05 · Derivatives

- [ ] Options chains, historical quotes, Greeks, expiration and assignment
- [ ] CFD spreads, financing, margin and close-out simulation
- [ ] Broker paper-account integration

Live execution is outside this prototype.
