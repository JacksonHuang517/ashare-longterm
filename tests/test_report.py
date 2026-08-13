from datetime import date

from ashare_longterm.models import PriceRecord
from ashare_longterm.report import make_recommendations, render_html_report, render_markdown_table


def price(day: str, symbol: str, close: float):
    year, month, day_num = (int(part) for part in day.split("-"))
    return PriceRecord(date=date(year, month, day_num), symbol=symbol, close=close)


def test_make_recommendations_prefers_core_beginner_candidates():
    rows = [
        {
            "symbol": "600900.SH",
            "name": "600900",
            "quality_score": 48.0,
            "risk_score": 44.0,
            "period_return_pct": 22.0,
            "debt_to_asset": 0.58,
            "pe_ttm": 80.0,
            "pb": 8.0,
            "notes": "expensive valuation",
        },
        {
            "symbol": "600036.SH",
            "name": "600036",
            "quality_score": 41.0,
            "risk_score": 0.0,
            "period_return_pct": 58.0,
            "debt_to_asset": 0.90,
            "pe_ttm": 80.0,
            "pb": 8.0,
            "notes": "high debt-to-asset;expensive valuation",
        },
    ]
    dividends = {"600900.SH": {"name": "长江电力", "dividend_count": 27, "annual_dividend": 3.67}}

    recommendations = make_recommendations(rows, dividends, limit=1)

    assert recommendations[0]["symbol"] == "600900.SH"
    assert recommendations[0]["display_name"] == "长江电力"
    assert recommendations[0]["recommendation_tier"] == "核心候选"


def test_render_html_report_contains_svg_charts_and_disclaimer():
    recommendations = [
        {
            "symbol": "600900.SH",
            "display_name": "长江电力",
            "recommendation_tier": "核心候选",
            "recommendation_score": 70.0,
            "reason": "防守型现金流",
            "risk": "估值需复核",
            "quality_score": 48.0,
            "risk_score": 44.0,
            "period_return_pct": 22.0,
            "dividend_count": 27,
            "annual_dividend": 3.67,
            "valuation_status": "估值接口缺失",
        }
    ]
    prices = {
        "600900.SH": [
            price("2025-01-01", "600900.SH", 10),
            price("2025-04-01", "600900.SH", 12),
        ]
    }

    html = render_html_report(recommendations, prices, source_note="真实数据测试")

    assert "A 股长线入门候选" in html
    assert "不构成投资建议" in html
    assert "<svg" in html
    assert "长江电力" in html


def test_render_markdown_table_contains_overall_fields():
    recommendations = [
        {
            "symbol": "600900.SH",
            "display_name": "长江电力",
            "recommendation_tier": "核心候选",
            "reason": "防守型现金流",
        }
    ]
    rows = [
        {
            "rank": "1",
            "symbol": "600900.SH",
            "name": "600900",
            "quality_score": "48.0",
            "risk_score": "44.0",
            "period_return_pct": "22.0",
            "roe": "0.15",
            "gross_margin": "0.61",
            "debt_to_asset": "0.58",
            "pe_ttm": "80.0",
            "pb": "8.0",
        }
    ]
    dividends = {"600900.SH": {"name": "长江电力", "dividend_count": 27, "annual_dividend": 3.67}}

    markdown = render_markdown_table(recommendations, rows, dividends)

    assert "A 股长线入门总体分析表" in markdown
    assert "不构成投资建议" in markdown
    assert "长江电力" in markdown
    assert "分红次数" in markdown
