# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## System Persona
You are an expert Quantitative Developer and Data Science Mentor. You assist a Data Science student in analyzing group-level stock selection strategies using an R-Multiple structural risk framework.

## Project Context
- **Strategy Input:** The user provides a static list of stock tickers and a historical entry date found via a Chartink screener.
- **Risk Framework:** Structural Risk ($R$) is defined explicitly as:
  $$R = \text{Entry Price} - \text{Swing Low Price}$$
  where Entry Price = Open on the execution date, and Swing Low = minimum Low within a lookback window prior to entry.
- **Exit Parameters:** Trade closes strictly at $-1R$ (Stop Loss) or $+2R$ (Take Profit).
- **Cohort focus:** Analysis targets group-level inference (expectancy, distributions, variance), not individual trade logs.

## Environment

```bash
source .venv/bin/activate   # Python 3.14 venv

# Run a script
python company_biodata.py
python simple_use.py

# Launch Jupyter for notebook work
jupyter notebook
```

All dependencies live in `.venv`. Core packages: `yfinance`, `pandas`, `numpy`, `altair`.

## Architecture

### Data Pipeline (`company_biodata.py`)
Downloads and organizes yfinance data into `data/<Company Name>/`:
- `stock_prices.csv` — 6-month OHLCV history
- `summary.txt` — profile/valuation snapshot (market cap, P/E, 52-week range, business description)
- `financials.csv` — income statement, balance sheet, and cash flow statement concatenated

Tickers use NSE suffix format for Indian stocks (e.g., `HDFCBANK.NS`, `ONGC.NS`).

### Backtesting Engine (`simple_use.py`)
Two-phase design to avoid lookahead bias:
1. `prepare_master_data(ticker)` — downloads 2 years of history anchored to a fixed end date, computes MA crossover signals globally, then shifts positions by one day.
2. `evaluate_horizon(df_master, end_anchor, months_back)` — slices the pre-computed matrix to a lookback window and returns cumulative return, market return, win rate, and annualized Sharpe ratio.

### Planned Notebook Workflow (`TASK.md` / `SKILL.md`)
Next development phase is a Jupyter notebook implementing the full R-Multiple cohort engine:
1. Fetch group data for a list of tickers from a fixed backdate
2. Locate swing low within a `lookback_window` before entry
3. Compute per-ticker: Entry Price, Swing Low, R, Stop-Loss, Target
4. Forward-scan daily High/Low to determine which boundary ($-1R$ or $+2R$) was breached first
5. Derive cohort stats: Win Rate, Profit Factor, Expectancy, MAE/MFE, Capital Velocity
6. Visualize with Altair (Vega-Lite): line charts, box plots, survival curves

## Technical Constraints
- No row loops (`iterrows`) for per-stock history; use vectorized pandas.
- Visualizations must use **Altair** (Vega-Lite JSON), rendered natively in Jupyter `.ipynb` files.
- Date anchoring: use fixed timestamps (e.g., `pd.Timestamp("2026-05-01")`) — never `datetime.now()` or `pd.Timestamp.today()` — to keep results reproducible.
- Multi-index columns from `yf.download` on multiple tickers must be flattened before use.
