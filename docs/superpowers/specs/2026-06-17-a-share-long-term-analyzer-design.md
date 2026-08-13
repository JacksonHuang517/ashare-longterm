# A Share Long Term Analyzer Design

## Goal

Build a local, testable A-share long-term analysis starter project for screening buy-and-hold candidates and validating low-frequency rebalancing ideas.

## Scope

The first version is a research tool, not a trading bot. It reads local CSV fundamentals and price data, calculates quality, valuation, dividend, and risk scores, ranks candidates, and runs a quarterly-style rebalance simulation. Live data adapters can be added later behind the same file formats.

## Architecture

- `ashare_longterm.models` defines typed records for fundamentals, prices, screening results, and backtest output.
- `ashare_longterm.scoring` turns fundamentals into explainable long-term scores.
- `ashare_longterm.backtest` simulates low-frequency equal-weight portfolios from ranked candidates.
- `ashare_longterm.data` loads CSV files into the model layer.
- `ashare_longterm.cli` exposes `screen` and `backtest` commands.

## Data Contract

Fundamentals CSV columns:

- `symbol`, `name`, `roe`, `roic`, `gross_margin`, `debt_to_asset`, `revenue_cagr_5y`, `profit_cagr_5y`, `dividend_yield`, `pe_ttm`, `pb`, `fcf_margin`

Prices CSV columns:

- `date`, `symbol`, `close`

Numeric fields use decimals such as `0.18` for 18 percent. Missing values are rejected with a clear error.

## Scoring

The score is deliberately simple and explainable:

- quality: ROE, ROIC, gross margin, free cash flow margin, revenue growth, profit growth
- valuation: lower PE and PB are better within sane bounds
- shareholder return: dividend yield
- balance-sheet risk: lower debt-to-asset is better

The CLI prints a ranked table with component scores so the result is inspectable.

## Backtest

The first backtest uses equal weights, selects the top `N` candidates at each rebalance date, and calculates portfolio value from close prices. It avoids minute data and intraday assumptions.

## Verification

Automated tests cover score ordering, debt/valuation penalties, CSV validation, and equal-weight backtest behavior. CLI smoke checks run against bundled sample data.
