from pathlib import Path

import pytest

from ashare_longterm.akshare_source import fetch_akshare_dataset, normalize_symbol
from ashare_longterm.data import load_fundamentals_csv, load_prices_csv


class FakeFrame:
    def __init__(self, rows):
        self._rows = rows
        self.empty = len(rows) == 0

    def to_dict(self, orient):
        assert orient == "records"
        return list(self._rows)


class FakeAkshare:
    def stock_individual_info_em(self, symbol):
        names = {"600519": "贵州茅台", "000333": "美的集团"}
        return FakeFrame([{"item": "股票简称", "value": names[symbol]}])

    def stock_bid_ask_em(self, symbol):
        values = {"600519": (28.0, 8.8), "000333": (14.0, 2.6)}
        pe, pb = values[symbol]
        return FakeFrame([{"item": "市盈率(动)", "value": pe}, {"item": "市净率", "value": pb}])

    def stock_zh_a_hist(self, symbol, period, start_date, end_date, adjust):
        assert period == "daily"
        assert start_date == "20250101"
        assert end_date == "20250103"
        assert adjust == "qfq"
        prices = {
            "600519": [
                {"日期": "2025-01-01", "收盘": 1600.0},
                {"日期": "2025-01-03", "收盘": 1620.0},
            ],
            "000333": [
                {"日期": "2025-01-01", "收盘": 60.0},
                {"日期": "2025-01-03", "收盘": 66.0},
            ],
        }
        return FakeFrame(prices[symbol])

    def stock_financial_abstract_new_ths(self, symbol, indicator):
        assert indicator == "按年度"
        rows = {
            "600519": [
                {"metric_name": "index_weighted_avg_roe", "value": "31.0"},
                {"metric_name": "sale_gross_margin", "value": "91.0"},
                {"metric_name": "assets_debt_ratio", "value": "19.0"},
            ],
            "000333": [
                {"metric_name": "index_weighted_avg_roe", "value": "22.0"},
                {"metric_name": "sale_gross_margin", "value": "25.0"},
                {"metric_name": "assets_debt_ratio", "value": "62.0"},
            ],
        }
        return FakeFrame(rows[symbol])


class FailingQuoteAkshare(FakeAkshare):
    def stock_individual_info_em(self, symbol):
        raise ConnectionError("remote closed")

    def stock_bid_ask_em(self, symbol):
        raise ConnectionError("remote closed")


class EmptyHistoryAkshare(FakeAkshare):
    def stock_zh_a_hist(self, symbol, period, start_date, end_date, adjust):
        return FakeFrame([])


class FlakyHistoryAkshare(FakeAkshare):
    def __init__(self):
        self.calls = 0

    def stock_zh_a_hist(self, symbol, period, start_date, end_date, adjust):
        self.calls += 1
        if self.calls == 1:
            raise ConnectionError("remote closed")
        return super().stock_zh_a_hist(symbol, period, start_date, end_date, adjust)


class FallbackHistoryAkshare(FakeAkshare):
    def stock_zh_a_hist(self, symbol, period, start_date, end_date, adjust):
        raise ConnectionError("eastmoney closed")

    def stock_zh_a_daily(self, symbol, start_date, end_date, adjust):
        assert symbol == "sh600519"
        assert start_date == "20250101"
        assert end_date == "20250103"
        assert adjust == "qfq"
        return FakeFrame(
            [
                {"date": "2025-01-01", "close": 1600.0},
                {"date": "2025-01-03", "close": 1620.0},
            ]
        )


class MissingValuationAkshare(FakeAkshare):
    def stock_bid_ask_em(self, symbol):
        return FakeFrame([{"item": "买一", "value": 100.0}])


class BlankValuationAkshare(FakeAkshare):
    def stock_bid_ask_em(self, symbol):
        return FakeFrame([{"item": "市盈率(动)", "value": "-"}, {"item": "市净率", "value": ""}])


def test_normalize_symbol_accepts_plain_and_suffixed_codes():
    assert normalize_symbol("600519") == "600519.SH"
    assert normalize_symbol("000333") == "000333.SZ"
    assert normalize_symbol("600519.SH") == "600519.SH"


def test_fetch_akshare_dataset_writes_standard_csv_files(tmp_path):
    report = fetch_akshare_dataset(
        symbols=["600519.SH", "000333.SZ"],
        start_date="20250101",
        end_date="20250103",
        out_dir=tmp_path,
        ak_client=FakeAkshare(),
    )

    fundamentals_path = tmp_path / "fundamentals.csv"
    prices_path = tmp_path / "prices.csv"
    report_path = tmp_path / "fetch_report.txt"

    assert report.fundamentals_path == fundamentals_path
    assert report.prices_path == prices_path
    assert report_path.exists()

    fundamentals = load_fundamentals_csv(fundamentals_path)
    prices = load_prices_csv(prices_path)

    assert [item.symbol for item in fundamentals] == ["600519.SH", "000333.SZ"]
    assert fundamentals[0].name == "贵州茅台"
    assert fundamentals[0].roe == 0.31
    assert fundamentals[0].gross_margin == 0.91
    assert fundamentals[0].debt_to_asset == 0.19
    assert fundamentals[0].pe_ttm == 28.0
    assert fundamentals[0].pb == 8.8
    assert len(prices) == 4
    assert prices[0].symbol == "000333.SZ"


def test_fetch_akshare_dataset_rejects_empty_history(tmp_path):
    with pytest.raises(ValueError, match="returned no historical prices"):
        fetch_akshare_dataset(
            symbols=["600519"],
            start_date="20250101",
            end_date="20250103",
            out_dir=tmp_path,
            ak_client=EmptyHistoryAkshare(),
        )


def test_fetch_akshare_dataset_retries_transient_history_errors(tmp_path):
    ak_client = FlakyHistoryAkshare()

    report = fetch_akshare_dataset(
        symbols=["600519"],
        start_date="20250101",
        end_date="20250103",
        out_dir=tmp_path,
        ak_client=ak_client,
    )

    prices = load_prices_csv(report.prices_path)

    assert ak_client.calls == 2
    assert len(prices) == 2


def test_fetch_akshare_dataset_falls_back_to_sina_history(tmp_path):
    report = fetch_akshare_dataset(
        symbols=["600519"],
        start_date="20250101",
        end_date="20250103",
        out_dir=tmp_path,
        ak_client=FallbackHistoryAkshare(),
    )

    prices = load_prices_csv(report.prices_path)

    assert [price.close for price in prices] == [1600.0, 1620.0]
    assert any("used sina history fallback" in warning for warning in report.warnings)


def test_fetch_akshare_dataset_treats_quote_errors_as_warnings(tmp_path):
    report = fetch_akshare_dataset(
        symbols=["600519"],
        start_date="20250101",
        end_date="20250103",
        out_dir=tmp_path,
        ak_client=FailingQuoteAkshare(),
    )

    fundamentals = load_fundamentals_csv(report.fundamentals_path)

    assert fundamentals[0].name == "600519"
    assert fundamentals[0].pe_ttm == 80
    assert fundamentals[0].pb == 8
    assert any("quote info unavailable" in warning for warning in report.warnings)
    assert any("valuation quote unavailable" in warning for warning in report.warnings)


def test_fetch_akshare_dataset_warns_when_valuation_fields_are_missing(tmp_path):
    report = fetch_akshare_dataset(
        symbols=["600519"],
        start_date="20250101",
        end_date="20250103",
        out_dir=tmp_path,
        ak_client=MissingValuationAkshare(),
    )

    fundamentals = load_fundamentals_csv(report.fundamentals_path)

    assert fundamentals[0].pe_ttm == 80
    assert fundamentals[0].pb == 8
    assert any("valuation fields missing" in warning for warning in report.warnings)


def test_fetch_akshare_dataset_keeps_conservative_defaults_for_blank_valuation_values(tmp_path):
    report = fetch_akshare_dataset(
        symbols=["600519"],
        start_date="20250101",
        end_date="20250103",
        out_dir=tmp_path,
        ak_client=BlankValuationAkshare(),
    )

    fundamentals = load_fundamentals_csv(report.fundamentals_path)

    assert fundamentals[0].pe_ttm == 80
    assert fundamentals[0].pb == 8
