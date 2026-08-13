# Overall Analysis Table Design

## Goal

Add a single CSV table that combines fundamentals, long-term scores, price-window performance, data-quality flags, and simple action tiers.

## Scope

The table is a research summary, not investment advice or an automated trading signal. It consumes the existing standard `fundamentals.csv` and `prices.csv` files. It does not fetch new data, change the score model, or change backtest behavior.

## CLI

```bash
PYTHONPATH=src .venv/bin/python -m ashare_longterm.cli analyze \
  data/fundamentals.csv \
  data/prices.csv \
  --out output/analysis.csv \
  --top 50
```

## Columns

- rank, symbol, name
- total_score, quality_score, valuation_score, dividend_score, risk_score
- action_tier
- roe, roic, gross_margin, debt_to_asset, revenue_cagr_5y, profit_cagr_5y, dividend_yield, pe_ttm, pb, fcf_margin
- first_date, last_date, first_close, last_close, period_return_pct, price_points
- data_quality, notes

## Action Tiers

- `candidate`: total score is at least 65, risk score is at least 30, and there are no high-debt or expensive-valuation notes.
- `watch`: total score is at least 50.
- `avoid`: everything else.

The tier is deliberately conservative and explainable. Users should still inspect industry, valuation history, disclosures, and generated warnings.

## Testing

Tests cover table ordering, price-window calculations, data-quality flags, and CLI output file creation.
