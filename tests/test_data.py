import pytest

from ashare_longterm.data import load_fundamentals_csv, load_prices_csv


def test_load_fundamentals_csv_parses_numeric_fields(tmp_path):
    path = tmp_path / "fundamentals.csv"
    path.write_text(
        "symbol,name,roe,roic,gross_margin,debt_to_asset,revenue_cagr_5y,profit_cagr_5y,dividend_yield,pe_ttm,pb,fcf_margin\n"
        "600000.SH,Example A,0.18,0.16,0.42,0.35,0.12,0.14,0.035,18,2.2,0.10\n",
        encoding="utf-8",
    )

    records = load_fundamentals_csv(path)

    assert len(records) == 1
    assert records[0].symbol == "600000.SH"
    assert records[0].roe == 0.18
    assert records[0].pe_ttm == 18.0


def test_load_fundamentals_csv_rejects_missing_columns(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("symbol,name,roe\n600000.SH,Example A,0.18\n", encoding="utf-8")

    with pytest.raises(ValueError, match="missing required columns"):
        load_fundamentals_csv(path)


def test_load_prices_csv_orders_prices_by_date(tmp_path):
    path = tmp_path / "prices.csv"
    path.write_text(
        "date,symbol,close\n"
        "2025-04-01,600000.SH,11\n"
        "2025-01-01,600000.SH,10\n",
        encoding="utf-8",
    )

    prices = load_prices_csv(path)

    assert [price.close for price in prices] == [10.0, 11.0]
