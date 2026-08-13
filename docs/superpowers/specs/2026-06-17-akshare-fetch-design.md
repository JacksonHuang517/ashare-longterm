# AKShare Fetch Design

## Goal

Add an AKShare data-source adapter that generates the existing `fundamentals.csv` and `prices.csv` schema for a small list of A-share symbols.

## Scope

The first adapter is intentionally small and inspectable. It accepts explicit stock codes such as `600519` or `600519.SH`, fetches current quote fields and historical daily close prices through AKShare, and writes standard CSV files that the existing `screen` and `backtest` commands already understand.

This version does not build a full-market data warehouse, does not connect brokers, and does not require Tushare tokens.

## Data Source Mapping

- Quote and valuation fields are attempted per symbol through AKShare individual quote interfaces. Missing quote fields are warnings, not hard failures.
- Historical close prices come first from `ak.stock_zh_a_hist(symbol=..., period="daily", start_date=..., end_date=..., adjust=...)`; if the Eastmoney endpoint is unavailable, the adapter falls back to `ak.stock_zh_a_daily(symbol=..., start_date=..., end_date=..., adjust=...)`.
- Optional financial indicators are attempted with `ak.stock_financial_abstract_new_ths(symbol=..., indicator="按年度")` when available. Missing financial fields are filled with conservative defaults and recorded in an `fetch_report.txt` warning file.

## CLI

```bash
PYTHONPATH=src .venv/bin/python -m ashare_longterm.cli fetch-akshare \
  --symbols 600519,000333,600036 \
  --start-date 20250101 \
  --end-date 20250701 \
  --out-dir data
```

Outputs:

- `data/fundamentals.csv`
- `data/prices.csv`
- `data/fetch_report.txt`

## Error Handling

The adapter fails clearly when AKShare is not installed or no historical prices are returned. Per-symbol missing quote or financial metrics do not fail the run; they are warnings because AKShare web-backed endpoints can change. Missing valuation fields use conservative expensive defaults.

## Testing

Tests use fake AKShare-like objects instead of live network calls. They verify symbol normalization, CSV generation, missing-symbol errors, and CLI argument wiring.
