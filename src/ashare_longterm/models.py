from dataclasses import dataclass
from datetime import date
from typing import List


@dataclass(frozen=True)
class FundamentalRecord:
    symbol: str
    name: str
    roe: float
    roic: float
    gross_margin: float
    debt_to_asset: float
    revenue_cagr_5y: float
    profit_cagr_5y: float
    dividend_yield: float
    pe_ttm: float
    pb: float
    fcf_margin: float


@dataclass(frozen=True)
class PriceRecord:
    date: date
    symbol: str
    close: float


@dataclass(frozen=True)
class ScreeningResult:
    symbol: str
    name: str
    total_score: float
    quality_score: float
    valuation_score: float
    dividend_score: float
    risk_score: float
    notes: List[str]


@dataclass(frozen=True)
class EquityPoint:
    date: date
    portfolio_value: float


@dataclass(frozen=True)
class BacktestReport:
    selected_symbols: List[str]
    equity_curve: List[EquityPoint]
    total_return: float
    annualized_return: float
    max_drawdown: float
