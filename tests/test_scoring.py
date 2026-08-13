from ashare_longterm.models import FundamentalRecord
from ashare_longterm.scoring import rank_fundamentals, score_fundamental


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


def test_quality_value_and_balance_sheet_drive_ranking():
    durable = make_record("600000.SH")
    fragile = make_record(
        "000001.SZ",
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

    ranked = rank_fundamentals([fragile, durable])

    assert [item.symbol for item in ranked] == ["600000.SH", "000001.SZ"]
    assert ranked[0].total_score > ranked[1].total_score
    assert ranked[0].quality_score > ranked[1].quality_score
    assert ranked[0].valuation_score > ranked[1].valuation_score
    assert ranked[0].risk_score > ranked[1].risk_score


def test_extreme_debt_and_expensive_valuation_are_penalized():
    healthy = score_fundamental(make_record("600000.SH", debt_to_asset=0.25, pe_ttm=15, pb=1.8))
    stretched = score_fundamental(make_record("000001.SZ", debt_to_asset=0.92, pe_ttm=120, pb=12))

    assert healthy.risk_score > stretched.risk_score
    assert healthy.valuation_score > stretched.valuation_score
    assert stretched.risk_score == 0
