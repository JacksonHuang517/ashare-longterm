from datetime import date

from ashare_longterm.backtest import run_equal_weight_backtest
from ashare_longterm.models import PriceRecord, ScreeningResult


def result(symbol: str, score: float) -> ScreeningResult:
    return ScreeningResult(
        symbol=symbol,
        name=symbol,
        total_score=score,
        quality_score=score,
        valuation_score=score,
        dividend_score=score,
        risk_score=score,
        notes=[],
    )


def price(day: str, symbol: str, close: float) -> PriceRecord:
    year, month, day_num = (int(part) for part in day.split("-"))
    return PriceRecord(date=date(year, month, day_num), symbol=symbol, close=close)


def test_equal_weight_backtest_tracks_top_ranked_candidates():
    ranked = [result("600000.SH", 90), result("000001.SZ", 70), result("600519.SH", 60)]
    prices = [
        price("2025-01-01", "600000.SH", 10),
        price("2025-01-01", "000001.SZ", 20),
        price("2025-01-01", "600519.SH", 100),
        price("2025-04-01", "600000.SH", 12),
        price("2025-04-01", "000001.SZ", 18),
        price("2025-04-01", "600519.SH", 110),
    ]

    report = run_equal_weight_backtest(ranked, prices, top_n=2, initial_cash=10000)

    assert report.selected_symbols == ["600000.SH", "000001.SZ"]
    assert len(report.equity_curve) == 2
    assert report.equity_curve[-1].portfolio_value == 10500.0
    assert report.total_return == 0.05


def test_equal_weight_backtest_uses_common_price_dates():
    ranked = [result("600000.SH", 90), result("000001.SZ", 70)]
    prices = [
        price("2025-01-01", "600000.SH", 10),
        price("2025-01-01", "000001.SZ", 20),
        price("2025-02-01", "600000.SH", 11),
        price("2025-03-01", "600000.SH", 12),
        price("2025-03-01", "000001.SZ", 22),
    ]

    report = run_equal_weight_backtest(ranked, prices, top_n=2, initial_cash=10000)

    assert [point.date.isoformat() for point in report.equity_curve] == ["2025-01-01", "2025-03-01"]
    assert report.equity_curve[-1].portfolio_value == 11500.0
