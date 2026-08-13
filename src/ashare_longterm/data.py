import csv
from datetime import date
from pathlib import Path
from typing import Iterable, List, Sequence

from ashare_longterm.models import FundamentalRecord, PriceRecord


FUNDAMENTAL_COLUMNS = (
    "symbol",
    "name",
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
)

PRICE_COLUMNS = ("date", "symbol", "close")


def _read_rows(path: Path, required_columns: Sequence[str]) -> List[dict]:
    with Path(path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = set(reader.fieldnames or [])
        missing = [column for column in required_columns if column not in fieldnames]
        if missing:
            raise ValueError(f"{path} missing required columns: {', '.join(missing)}")
        return list(reader)


def _float(row: dict, key: str) -> float:
    raw = row.get(key, "")
    if raw == "":
        raise ValueError(f"missing numeric value for {key}")
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"invalid numeric value for {key}: {raw}") from exc


def load_fundamentals_csv(path: Path) -> List[FundamentalRecord]:
    rows = _read_rows(Path(path), FUNDAMENTAL_COLUMNS)
    records = []
    for row in rows:
        records.append(
            FundamentalRecord(
                symbol=row["symbol"],
                name=row["name"],
                roe=_float(row, "roe"),
                roic=_float(row, "roic"),
                gross_margin=_float(row, "gross_margin"),
                debt_to_asset=_float(row, "debt_to_asset"),
                revenue_cagr_5y=_float(row, "revenue_cagr_5y"),
                profit_cagr_5y=_float(row, "profit_cagr_5y"),
                dividend_yield=_float(row, "dividend_yield"),
                pe_ttm=_float(row, "pe_ttm"),
                pb=_float(row, "pb"),
                fcf_margin=_float(row, "fcf_margin"),
            )
        )
    return records


def load_prices_csv(path: Path) -> List[PriceRecord]:
    rows = _read_rows(Path(path), PRICE_COLUMNS)
    prices = [
        PriceRecord(
            date=date.fromisoformat(row["date"]),
            symbol=row["symbol"],
            close=_float(row, "close"),
        )
        for row in rows
    ]
    return sorted(prices, key=lambda item: (item.date, item.symbol))


def group_prices_by_date(prices: Iterable[PriceRecord]) -> dict:
    grouped = {}
    for price in prices:
        grouped.setdefault(price.date, {})[price.symbol] = price.close
    return grouped
