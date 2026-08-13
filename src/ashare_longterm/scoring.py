from typing import Iterable, List

from ashare_longterm.models import FundamentalRecord, ScreeningResult


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def _higher_is_better(value: float, floor: float, ceiling: float) -> float:
    return _clamp((value - floor) / (ceiling - floor) * 100)


def _lower_is_better(value: float, floor: float, ceiling: float) -> float:
    return _clamp((ceiling - value) / (ceiling - floor) * 100)


def score_fundamental(record: FundamentalRecord) -> ScreeningResult:
    quality_score = (
        _higher_is_better(record.roe, 0.03, 0.25) * 0.22
        + _higher_is_better(record.roic, 0.03, 0.22) * 0.22
        + _higher_is_better(record.gross_margin, 0.10, 0.55) * 0.16
        + _higher_is_better(record.fcf_margin, -0.05, 0.18) * 0.16
        + _higher_is_better(record.revenue_cagr_5y, -0.05, 0.20) * 0.12
        + _higher_is_better(record.profit_cagr_5y, -0.08, 0.25) * 0.12
    )

    pe_score = _lower_is_better(record.pe_ttm, 8.0, 80.0)
    pb_score = _lower_is_better(record.pb, 0.8, 8.0)
    valuation_score = pe_score * 0.65 + pb_score * 0.35

    dividend_score = _higher_is_better(record.dividend_yield, 0.0, 0.06)
    risk_score = _lower_is_better(record.debt_to_asset, 0.25, 0.85)

    total_score = (
        quality_score * 0.45
        + valuation_score * 0.25
        + dividend_score * 0.15
        + risk_score * 0.15
    )

    notes = []
    if record.debt_to_asset >= 0.75:
        notes.append("high debt-to-asset")
    if record.pe_ttm >= 60 or record.pb >= 6:
        notes.append("expensive valuation")
    if record.fcf_margin < 0:
        notes.append("negative free cash flow margin")

    return ScreeningResult(
        symbol=record.symbol,
        name=record.name,
        total_score=round(total_score, 2),
        quality_score=round(quality_score, 2),
        valuation_score=round(valuation_score, 2),
        dividend_score=round(dividend_score, 2),
        risk_score=round(risk_score, 2),
        notes=notes,
    )


def rank_fundamentals(records: Iterable[FundamentalRecord]) -> List[ScreeningResult]:
    scored = [score_fundamental(record) for record in records]
    return sorted(scored, key=lambda item: (-item.total_score, item.symbol))
