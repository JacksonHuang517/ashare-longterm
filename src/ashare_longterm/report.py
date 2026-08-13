import csv
import html
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from ashare_longterm.data import load_prices_csv
from ashare_longterm.models import PriceRecord


METADATA = {
    "600519.SH": {
        "name": "贵州茅台",
        "theme": "高端白酒 / 消费品牌",
        "reason": "ROE、毛利率、低负债都很突出，适合理解“好生意但不一定便宜”的长线样本。",
        "risk": "估值敏感、消费周期和价格带变化需要持续跟踪；本次 PE/PB 未可靠取得。",
        "profile": "核心候选",
    },
    "000333.SZ": {
        "name": "美的集团",
        "theme": "家电制造 / 全球化",
        "reason": "ROE 稳定、现金分红记录较好，业务比多数成长股更容易理解。",
        "risk": "地产链、海外需求和原材料成本会影响利润率。",
        "profile": "核心候选",
    },
    "600900.SH": {
        "name": "长江电力",
        "theme": "水电 / 公用事业",
        "reason": "防守属性强、分红次数多、价格波动相对温和，适合作为长线入门的现金流样本。",
        "risk": "成长性较慢，电价、水文和资产注入节奏会影响预期。",
        "profile": "核心候选",
    },
    "601088.SH": {
        "name": "中国神华",
        "theme": "煤电一体 / 高分红",
        "reason": "低负债、分红记录靠前，适合理解高分红资产的收益来源。",
        "risk": "煤价周期和能源政策会影响利润，不能只看历史涨幅。",
        "profile": "核心候选",
    },
    "600941.SH": {
        "name": "中国移动",
        "theme": "运营商 / 防守分红",
        "reason": "负债率低、业务稳定、A 股上市后分红频次较高，适合偏防守配置观察。",
        "risk": "增长弹性有限，估值和分红承诺需要复核。",
        "profile": "核心候选",
    },
    "300760.SZ": {
        "name": "迈瑞医疗",
        "theme": "医疗器械 / 国产替代",
        "reason": "ROE、毛利率和负债指标优秀，适合作为医疗成长质量样本。",
        "risk": "近阶段价格回撤较大，医疗反腐、集采和海外需求都需跟踪。",
        "profile": "进阶观察",
    },
    "300750.SZ": {
        "name": "宁德时代",
        "theme": "动力电池 / 新能源",
        "reason": "价格弹性和产业地位突出，适合作为成长股观察样本。",
        "risk": "行业竞争、价格战和资本开支周期强，不适合作为新手唯一核心仓。",
        "profile": "进阶观察",
    },
    "601899.SH": {
        "name": "紫金矿业",
        "theme": "有色金属 / 资源",
        "reason": "本轮价格趋势强、ROE 较高，可作为周期资源股观察样本。",
        "risk": "金铜价格周期强，适合卫星仓位而非入门核心。",
        "profile": "进阶观察",
    },
}


CORE_ORDER = ["600900.SH", "601088.SH", "000333.SZ", "600941.SH", "600519.SH"]


def load_analysis_rows(path: Path) -> List[dict]:
    with Path(path).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_dividend_summary(path: Path) -> Dict[str, dict]:
    if not Path(path).exists():
        return {}
    result = {}
    with Path(path).open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            code = str(row.get("代码", "")).zfill(6)
            suffix = ".SH" if code.startswith(("5", "6", "9")) else ".SZ"
            result[f"{code}{suffix}"] = {
                "name": row.get("名称") or code,
                "dividend_count": _float(row.get("分红次数")),
                "annual_dividend": _float(row.get("年均股息")),
                "total_dividend": _float(row.get("累计股息")),
            }
    return result


def group_prices_by_symbol(prices: Iterable[PriceRecord]) -> Dict[str, List[PriceRecord]]:
    grouped: Dict[str, List[PriceRecord]] = {}
    for item in prices:
        grouped.setdefault(item.symbol, []).append(item)
    return {symbol: sorted(items, key=lambda item: item.date) for symbol, items in grouped.items()}


def _float(value, default: float = 0.0) -> float:
    try:
        if value in (None, "", "nan"):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _is_missing(value) -> bool:
    return value in (None, "", "nan")


def _trend_score(period_return_pct: float) -> float:
    return max(0.0, min(100.0, (period_return_pct + 30.0) / 130.0 * 100.0))


def _valuation_missing(row: dict) -> bool:
    return _float(row.get("pe_ttm")) >= 80 and _float(row.get("pb")) >= 8


def make_recommendations(rows: Iterable[dict], dividends: Dict[str, dict], limit: int = 8) -> List[dict]:
    by_symbol = {row["symbol"]: row for row in rows}
    recommendations = []
    ordered_symbols = CORE_ORDER + [
        symbol for symbol in by_symbol if symbol not in CORE_ORDER and symbol in METADATA
    ]
    for symbol in ordered_symbols:
        if symbol not in by_symbol:
            continue
        row = by_symbol[symbol]
        meta = METADATA.get(symbol, {})
        dividend = dividends.get(symbol, {})
        dividend_count = _float(dividend.get("dividend_count"))
        dividend_score = min(100.0, dividend_count / 25.0 * 100.0)
        period_return = _float(row.get("period_return_pct"))
        quality_score = _float(row.get("quality_score"))
        risk_score = _float(row.get("risk_score"))
        recommendation_score = (
            quality_score * 0.42
            + risk_score * 0.23
            + _trend_score(period_return) * 0.15
            + dividend_score * 0.20
        )
        recommendations.append(
            {
                "symbol": symbol,
                "display_name": dividend.get("name") or meta.get("name") or row.get("name") or symbol,
                "theme": meta.get("theme", ""),
                "recommendation_tier": meta.get("profile", "观察"),
                "recommendation_score": round(recommendation_score, 1),
                "quality_score": quality_score,
                "risk_score": risk_score,
                "period_return_pct": round(period_return, 2),
                "dividend_count": int(dividend_count),
                "annual_dividend": _float(dividend.get("annual_dividend")),
                "total_dividend": _float(dividend.get("total_dividend")),
                "valuation_status": "估值接口缺失，按保守默认处理" if _valuation_missing(row) else "估值已取得",
                "reason": meta.get("reason", ""),
                "risk": meta.get("risk", ""),
                "debt_to_asset": _float(row.get("debt_to_asset")),
                "roe": _float(row.get("roe")),
                "gross_margin": _float(row.get("gross_margin")),
            }
        )
    core = [item for item in recommendations if item["recommendation_tier"] == "核心候选"]
    others = [item for item in recommendations if item["recommendation_tier"] != "核心候选"]
    return (core + sorted(others, key=lambda item: item["recommendation_score"], reverse=True))[:limit]


def _line_chart(prices: List[PriceRecord], width: int = 420, height: int = 120) -> str:
    if len(prices) < 2:
        return "<svg></svg>"
    values = [item.close for item in prices]
    lo, hi = min(values), max(values)
    span = hi - lo or 1
    points = []
    for index, value in enumerate(values):
        x = index / (len(values) - 1) * (width - 24) + 12
        y = height - 12 - (value - lo) / span * (height - 24)
        points.append(f"{x:.1f},{y:.1f}")
    start = values[0]
    end = values[-1]
    color = "#147a4a" if end >= start else "#b42318"
    return (
        f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="价格走势">'
        f'<rect width="{width}" height="{height}" fill="#f8fafc"/>'
        f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" stroke-width="3"/>'
        f'<text x="12" y="18" font-size="12" fill="#475569">{prices[0].date.isoformat()}</text>'
        f'<text x="{width-112}" y="{height-10}" font-size="12" fill="#475569">{prices[-1].date.isoformat()}</text>'
        "</svg>"
    )


def _bar(value: float, label: str) -> str:
    width = max(0, min(100, value))
    return (
        f'<div class="bar-row"><span>{html.escape(label)}</span>'
        f'<div class="bar"><i style="width:{width:.1f}%"></i></div>'
        f'<b>{value:.1f}</b></div>'
    )


def render_html_report(recommendations: List[dict], prices: Dict[str, List[PriceRecord]], source_note: str) -> str:
    cards = []
    for item in recommendations:
        symbol = item["symbol"]
        cards.append(
            f"""
            <section class="card">
              <div class="card-head">
                <div>
                  <h2>{html.escape(item['display_name'])} <small>{symbol}</small></h2>
                  <p>{html.escape(item.get('theme', ''))} · {html.escape(item['recommendation_tier'])}</p>
                </div>
                <strong>{item['recommendation_score']}</strong>
              </div>
              {_line_chart(prices.get(symbol, []))}
              <div class="metrics">
                {_bar(item['quality_score'], '质量')}
                {_bar(item['risk_score'], '资产负债风险')}
                {_bar(max(0, min(100, item['period_return_pct'])), '区间涨幅')}
              </div>
              <dl>
                <dt>推荐逻辑</dt><dd>{html.escape(item['reason'])}</dd>
                <dt>主要风险</dt><dd>{html.escape(item['risk'])}</dd>
                <dt>分红记录</dt><dd>分红 {item['dividend_count']} 次，年均股息 {item['annual_dividend']:.2f}</dd>
                <dt>数据提示</dt><dd>{html.escape(item['valuation_status'])}</dd>
              </dl>
            </section>
            """
        )
    generated_note = html.escape(source_note)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>A 股长线入门候选报告</title>
  <style>
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; color: #102033; background: #f5f7fb; }}
    header {{ padding: 32px 5vw 20px; background: #ffffff; border-bottom: 1px solid #dbe3ef; }}
    h1 {{ margin: 0 0 10px; font-size: 30px; letter-spacing: 0; }}
    header p {{ margin: 6px 0; max-width: 980px; line-height: 1.65; color: #43536a; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 18px; padding: 22px 5vw 40px; }}
    .card {{ background: #fff; border: 1px solid #dbe3ef; border-radius: 8px; padding: 18px; box-shadow: 0 4px 16px rgba(15, 23, 42, .04); }}
    .card-head {{ display: flex; justify-content: space-between; gap: 12px; align-items: start; }}
    h2 {{ margin: 0; font-size: 21px; }}
    small {{ color: #64748b; font-weight: 500; }}
    .card-head p {{ margin: 6px 0 12px; color: #64748b; }}
    .card-head strong {{ font-size: 26px; color: #0f766e; }}
    svg {{ width: 100%; height: auto; border: 1px solid #e2e8f0; border-radius: 6px; margin: 8px 0 14px; }}
    .bar-row {{ display: grid; grid-template-columns: 86px 1fr 42px; gap: 8px; align-items: center; margin: 8px 0; font-size: 13px; }}
    .bar {{ height: 8px; background: #e2e8f0; border-radius: 999px; overflow: hidden; }}
    .bar i {{ display: block; height: 100%; background: #2563eb; }}
    dl {{ margin: 14px 0 0; }}
    dt {{ font-weight: 700; margin-top: 10px; }}
    dd {{ margin: 4px 0 0; color: #334155; line-height: 1.55; }}
    footer {{ padding: 0 5vw 30px; color: #64748b; font-size: 13px; line-height: 1.6; }}
  </style>
</head>
<body>
  <header>
    <h1>A 股长线入门候选</h1>
    <p>这是基于本地真实 AKShare 拉取数据生成的研究报告，覆盖价格走势、财务质量、负债风险和分红历史。它不构成投资建议，也不是买入指令；适合用作入门学习和后续人工复核清单。</p>
    <p>{generated_note}</p>
  </header>
  <main class="grid">
    {''.join(cards)}
  </main>
  <footer>
    数据口径：价格区间来自 data/prices.csv；财务质量来自 AKShare 财务摘要；分红历史来自 AKShare 历史分红统计。估值接口在本机网络下不稳定，报告已显式标注估值缺失。
  </footer>
</body>
</html>"""


def _markdown_cell(value) -> str:
    return str(value).replace("|", "/")


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def _ratio_cell(value) -> str:
    if _is_missing(value):
        return "N/A"
    return _pct(_float(value))


def render_markdown_table(recommendations: List[dict], rows: List[dict], dividends: Dict[str, dict]) -> str:
    by_recommendation = {item["symbol"]: item for item in recommendations}
    lines = [
        "# A 股长线入门总体分析表",
        "",
        "说明：这是基于真实 AKShare 数据生成的研究候选表，不构成投资建议，也不是买入指令。估值 PE/PB 本次接口不稳定，已在表内标注。",
        "",
        "| 排名 | 股票 | 长线定位 | 主题 | 质量分 | 负债风险分 | 区间涨跌 | ROE | 毛利率 | 资产负债率 | 分红次数 | 年均股息 | 结论/风险 |",
        "|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in sorted(rows, key=lambda item: int(float(item.get("rank", 999)))):
        symbol = row["symbol"]
        recommendation = by_recommendation.get(symbol)
        meta = METADATA.get(symbol, {})
        dividend = dividends.get(symbol, {})
        display_name = dividend.get("name") or meta.get("name") or row.get("name") or symbol
        tier = recommendation["recommendation_tier"] if recommendation else "观察/暂不作为入门核心"
        conclusion = recommendation["reason"] if recommendation else "保留在候选池，用于对比行业、周期和估值修复；暂不放入新手核心清单。"
        if _valuation_missing(row):
            conclusion = f"{conclusion} 估值需复核。"
        lines.append(
            "| {rank} | {name} `{symbol}` | {tier} | {theme} | {quality:.1f} | {risk_score:.1f} | {ret:.1f}% | {roe} | {gross} | {debt} | {div_count} | {annual:.2f} | {conclusion} |".format(
                rank=row.get("rank", ""),
                name=_markdown_cell(display_name),
                symbol=symbol,
                tier=_markdown_cell(tier),
                theme=_markdown_cell(meta.get("theme", "行业样本")),
                quality=_float(row.get("quality_score")),
                risk_score=_float(row.get("risk_score")),
                ret=_float(row.get("period_return_pct")),
                roe=_ratio_cell(row.get("roe")),
                gross=_ratio_cell(row.get("gross_margin")),
                debt=_ratio_cell(row.get("debt_to_asset")),
                div_count=int(_float(dividend.get("dividend_count"))),
                annual=_float(dividend.get("annual_dividend")),
                conclusion=_markdown_cell(conclusion),
            )
        )
    lines.extend(
        [
            "",
            "核心入门候选优先看：长江电力、中国神华、美的集团、中国移动、贵州茅台。",
            "进阶观察用于学习不同风险来源：迈瑞医疗代表医疗成长，宁德时代代表新能源成长，紫金矿业代表资源周期。",
        ]
    )
    return "\n".join(lines) + "\n"


def write_html_report(path: Path, html_text: str) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html_text, encoding="utf-8")


def write_markdown_report(path: Path, markdown_text: str) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(markdown_text, encoding="utf-8")


def build_report(
    analysis_path: Path,
    prices_path: Path,
    dividends_path: Path,
    output_path: Path,
    limit: int = 8,
    markdown_path: Optional[Path] = None,
) -> List[dict]:
    rows = load_analysis_rows(analysis_path)
    dividends = load_dividend_summary(dividends_path)
    prices = group_prices_by_symbol(load_prices_csv(prices_path))
    recommendations = make_recommendations(rows, dividends, limit=limit)
    html_text = render_html_report(
        recommendations,
        prices,
        source_note=f"数据文件：{analysis_path}, {prices_path}, {dividends_path}",
    )
    write_html_report(output_path, html_text)
    if markdown_path:
        write_markdown_report(markdown_path, render_markdown_table(recommendations, rows, dividends))
    return recommendations
