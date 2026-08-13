import csv
from datetime import date

from ashare_longterm.analysis import ANALYSIS_COLUMNS, build_analysis_rows, write_analysis_csv
from ashare_longterm.models import FundamentalRecord, PriceRecord


def make_record(symbol: str, **overrides):
    values = {
        "symbol": symbol,
        "name": symbol,
        "roe": 0.18,
        "roic": 0.16,
        "gross_margin": 0.42,
        "debt_to_asset": 0.35,
        "revenue_cagr_5y": 0.12,
        "profit_cagr_5y": 0.14,
        "dividend_yield": 0.035,
        "pe_ttm": 18.0,
        "pb": 2.2,
        "fcf_margin": 0.10,
    }
    values.update(overrides)
    return FundamentalRecord(**values)


def price(day: str, symbol: str, close: float):
    year, month, day_num = (int(part) for part in day.split("-"))
    return PriceRecord(date=date(year, month, day_num), symbol=symbol, close=close)


def test_build_analysis_rows_combines_scores_prices_and_action_tier():
    durable = make_record("600000.SH", name="Durable")
    fragile = make_record(
        "000001.SZ",
        name="Fragile",
        roe=0.06,
        roic=0.04,
        gross_margin=0.18,
        debt_to_asset=0.78,
        revenue_cagr_5y=0.01,
        profit_cagr_5y=-0.03,
        dividend_yield=0.0,
        pe_ttm=75.0,
        pb=7.0,
        fcf_margin=-0.02,
    )
    prices = [
        price("2025-01-01", "600000.SH", 10),
        price("2025-04-01", "600000.SH", 12),
        price("2025-01-01", "000001.SZ", 20),
        price("2025-04-01", "000001.SZ", 18),
    ]

    rows = build_analysis_rows([fragile, durable], prices)

    assert [row["symbol"] for row in rows] == ["600000.SH", "000001.SZ"]
    assert rows[0]["rank"] == 1
    assert rows[0]["period_return_pct"] == 20.0
    assert rows[0]["price_points"] == 2
    assert rows[0]["data_quality"] == "ok"
    assert rows[0]["action_tier"] == "candidate"
    assert rows[1]["action_tier"] == "avoid"
    assert "high debt-to-asset" in rows[1]["notes"]


def test_build_analysis_rows_flags_missing_price_history():
    rows = build_analysis_rows([make_record("600000.SH")], [])

    assert rows[0]["first_date"] == ""
    assert rows[0]["period_return_pct"] == ""
    assert rows[0]["price_points"] == 0
    assert rows[0]["data_quality"] == "missing_price_history"
    assert rows[0]["action_tier"] == "watch"


def test_write_analysis_csv_uses_stable_columns(tmp_path):
    path = tmp_path / "analysis.csv"
    rows = build_analysis_rows(
        [make_record("600000.SH")],
        [price("2025-01-01", "600000.SH", 10), price("2025-04-01", "600000.SH", 12)],
    )

    write_analysis_csv(path, rows)

    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        loaded = list(reader)

    assert reader.fieldnames == ANALYSIS_COLUMNS
    assert loaded[0]["symbol"] == "600000.SH"
    assert loaded[0]["period_return_pct"] == "20.0"
