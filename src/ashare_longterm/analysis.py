import csv
from pathlib import Path
from typing import Iterable, List

from ashare_longterm.models import FundamentalRecord, PriceRecord
from ashare_longterm.scoring import rank_fundamentals


ANALYSIS_COLUMNS = [
    "rank",
    "symbol",
    "name",
    "total_score",
    "quality_score",
    "valuation_score",
    "dividend_score",
    "risk_score",
    "action_tier",
    "roe",
    "roic",
    "gross_margin",
    "debt_to_asset",
    "revenue_cagr_5y",
    "profit_cagr_5y",
    "dividend_yield",
    "pe_ttm",
    "pb",
    "fcf_margin",
    "first_date",
    "last_date",
    "first_close",
    "last_close",
    "period_return_pct",
    "price_points",
    "data_quality",
    "notes",
]


def _group_prices(prices: Iterable[PriceRecord]) -> dict:
    grouped = {}
    for item in prices:
        grouped.setdefault(item.symbol, []).append(item)
    for symbol in grouped:
        grouped[symbol] = sorted(grouped[symbol], key=lambda item: item.date)
    return grouped


def _period_stats(price_rows: List[PriceRecord]) -> dict:
    if not price_rows:
        return {
            "first_date": "",
            "last_date": "",
            "first_close": "",
            "last_close": "",
            "period_return_pct": "",
            "price_points": 0,
            "data_quality": "missing_price_history",
        }
    if len(price_rows) == 1:
        only = price_rows[0]
        return {
            "first_date": only.date.isoformat(),
            "last_date": only.date.isoformat(),
            "first_close": only.close,
            "last_close": only.close,
            "period_return_pct": "",
            "price_points": 1,
            "data_quality": "insufficient_price_history",
        }

    first = price_rows[0]
    last = price_rows[-1]
    period_return = (last.close / first.close - 1) * 100 if first.close else 0.0
    return {
        "first_date": first.date.isoformat(),
        "last_date": last.date.isoformat(),
        "first_close": first.close,
        "last_close": last.close,
        "period_return_pct": round(period_return, 2),
        "price_points": len(price_rows),
        "data_quality": "ok",
    }


def _action_tier(total_score: float, risk_score: float, notes: List[str], data_quality: str) -> str:
    blocking_notes = {"high debt-to-asset", "expensive valuation", "negative free cash flow margin"}
    if data_quality == "ok" and total_score >= 65 and risk_score >= 30 and not blocking_notes.intersection(notes):
        return "candidate"
    if total_score >= 50:
        return "watch"
    return "avoid"


def build_analysis_rows(records: Iterable[FundamentalRecord], prices: Iterable[PriceRecord]) -> List[dict]:
    record_by_symbol = {record.symbol: record for record in records}
    prices_by_symbol = _group_prices(prices)
    rows = []

    for rank, scored in enumerate(rank_fundamentals(record_by_symbol.values()), start=1):
        record = record_by_symbol[scored.symbol]
        price_stats = _period_stats(prices_by_symbol.get(scored.symbol, []))
        rows.append(
            {
                "rank": rank,
                "symbol": scored.symbol,
                "name": scored.name,
                "total_score": scored.total_score,
                "quality_score": scored.quality_score,
                "valuation_score": scored.valuation_score,
                "dividend_score": scored.dividend_score,
                "risk_score": scored.risk_score,
                "action_tier": _action_tier(
                    scored.total_score,
                    scored.risk_score,
                    scored.notes,
                    price_stats["data_quality"],
                ),
                "roe": record.roe,
                "roic": record.roic,
                "gross_margin": record.gross_margin,
                "debt_to_asset": record.debt_to_asset,
                "revenue_cagr_5y": record.revenue_cagr_5y,
                "profit_cagr_5y": record.profit_cagr_5y,
                "dividend_yield": record.dividend_yield,
                "pe_ttm": record.pe_ttm,
                "pb": record.pb,
                "fcf_margin": record.fcf_margin,
                **price_stats,
                "notes": ";".join(scored.notes),
            }
        )
    return rows


def write_analysis_csv(path: Path, rows: Iterable[dict]) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=ANALYSIS_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
