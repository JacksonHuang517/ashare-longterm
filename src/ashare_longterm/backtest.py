from math import pow
from typing import Iterable, List

from ashare_longterm.data import group_prices_by_date
from ashare_longterm.models import BacktestReport, EquityPoint, PriceRecord, ScreeningResult


def _max_drawdown(values: List[float]) -> float:
    peak = values[0]
    drawdown = 0.0
    for value in values:
        peak = max(peak, value)
        if peak:
            drawdown = min(drawdown, value / peak - 1)
    return round(drawdown, 4)


def run_equal_weight_backtest(
    ranked: Iterable[ScreeningResult],
    prices: Iterable[PriceRecord],
    top_n: int = 10,
    initial_cash: float = 100000.0,
) -> BacktestReport:
    if top_n <= 0:
        raise ValueError("top_n must be positive")
    if initial_cash <= 0:
        raise ValueError("initial_cash must be positive")

    selected_symbols = [item.symbol for item in list(ranked)[:top_n]]
    if not selected_symbols:
        raise ValueError("at least one ranked candidate is required")

    prices_by_date = group_prices_by_date(prices)
    dates = [
        current_date
        for current_date in sorted(prices_by_date)
        if all(symbol in prices_by_date[current_date] for symbol in selected_symbols)
    ]
    if len(dates) < 2:
        raise ValueError("at least two common price dates are required")

    first_prices = prices_by_date[dates[0]]
    missing = [symbol for symbol in selected_symbols if symbol not in first_prices]
    if missing:
        raise ValueError(f"missing first-date prices for: {', '.join(missing)}")

    allocation = initial_cash / len(selected_symbols)
    shares = {symbol: allocation / first_prices[symbol] for symbol in selected_symbols}

    equity_curve = []
    for current_date in dates:
        day_prices = prices_by_date[current_date]
        value = 0.0
        for symbol in selected_symbols:
            value += shares[symbol] * day_prices[symbol]
        equity_curve.append(EquityPoint(date=current_date, portfolio_value=round(value, 2)))

    total_return = equity_curve[-1].portfolio_value / initial_cash - 1
    elapsed_days = (dates[-1] - dates[0]).days
    annualized = pow(1 + total_return, 365 / elapsed_days) - 1 if elapsed_days > 0 else total_return

    return BacktestReport(
        selected_symbols=selected_symbols,
        equity_curve=equity_curve,
        total_return=round(total_return, 4),
        annualized_return=round(annualized, 4),
        max_drawdown=_max_drawdown([point.portfolio_value for point in equity_curve]),
    )
