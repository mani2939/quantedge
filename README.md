# QuantEdge

A local Python research prototype for daily stocks and ETFs. No account, API key or packages required. The default prices are synthetic, including when real ticker names appear.

## Start on macOS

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
- [ ] Browser smoke test, mobile layout and journal reimport verification

### 02 · Market data and analytics

- [ ] Choose licensed US and UK history providers, check corporate actions and historical membership
- [ ] Store versioned prices in Parquet with DuckDB and exchange calendars
- [ ] Add data freshness checks and scheduled daily scans
- [ ] Add candlesticks, volume, RSI, MACD, ATR and sector comparisons
- [ ] Migrate HTTP layer to FastAPI and dashboard to Next.js with browser tests
- [ ] Add PostgreSQL persistence, migrations, CI and Docker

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
