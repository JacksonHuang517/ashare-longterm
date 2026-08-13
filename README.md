# A Share Longterm

一个本地 A 股长线分析起步项目：用可解释的质量、估值、分红、风险指标做候选池排序，并用低频等权组合做基础回测。

它不是荐股工具，也不连接券商交易。第一版故意使用 CSV 作为数据契约，方便先把分析逻辑、测试和本地数据仓库跑稳；后续可以用 AKShare、Tushare 或自己的数据任务生成同样格式的 CSV。

## Quickstart

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m pytest -q
.venv/bin/python -m ashare_longterm.cli screen examples/fundamentals.csv --top 5
.venv/bin/python -m ashare_longterm.cli backtest examples/fundamentals.csv examples/prices.csv --top 3
```

## Fetch Data From AKShare

安装数据源依赖：

```bash
.venv/bin/python -m pip install -e '.[data,dev]'
```

拉取一个小范围股票列表，生成本项目标准 CSV：

```bash
PYTHONPATH=src .venv/bin/python -m ashare_longterm.cli fetch-akshare \
  --symbols 600519,000333,600036 \
  --start-date 20250101 \
  --end-date 20250701 \
  --out-dir data
```

输出文件：

```text
data/fundamentals.csv
data/prices.csv
data/fetch_report.txt
```

然后继续跑筛选和回测：

```bash
PYTHONPATH=src .venv/bin/python -m ashare_longterm.cli analyze data/fundamentals.csv data/prices.csv --out output/analysis.csv
PYTHONPATH=src .venv/bin/python -m ashare_longterm.cli screen data/fundamentals.csv --top 30
PYTHONPATH=src .venv/bin/python -m ashare_longterm.cli backtest data/fundamentals.csv data/prices.csv --top 20
```

生成中文总体分析表和带走势 SVG 的 HTML 报告：

```bash
PYTHONPATH=src .venv/bin/python -m ashare_longterm.cli report \
  output/analysis.csv \
  data/prices.csv \
  --dividends data/dividend_summary.csv \
  --out output/reports/ashare_longterm_recommendations.html \
  --summary-md output/reports/overall_analysis_table.md \
  --top 8
```

输出文件：

```text
output/reports/overall_analysis_table.md
output/reports/ashare_longterm_recommendations.html
```

`analyze` 会输出一张总体分析表，包含：

- 综合排名和五类评分
- 简单分层：`candidate`、`watch`、`avoid`
- ROE、ROIC、毛利率、负债率、PE、PB、股息率等基本面字段
- 首末价格、区间涨跌幅、价格点数
- 数据质量和风险备注

`fetch-akshare` 当前逐只股票拉取数据：优先用东方财富接口补名称、PE、PB，用同花顺财务摘要接口补 ROE、毛利率、资产负债率，用东方财富日线获取收盘价；如果东方财富历史接口断开，会 fallback 到新浪日线接口。网页数据源字段偶尔变化，缺失字段会写入 `fetch_report.txt`。缺失估值会使用保守高估值默认值，避免被筛选模型误判成便宜。

## Fundamentals Schema

`examples/fundamentals.csv` 使用这些字段：

- `symbol`
- `name`
- `roe`
- `roic`
- `gross_margin`
- `debt_to_asset`
- `revenue_cagr_5y`
- `profit_cagr_5y`
- `dividend_yield`
- `pe_ttm`
- `pb`
- `fcf_margin`

比例统一用小数，例如 `0.18` 表示 18%。

## Prices Schema

`examples/prices.csv` 使用这些字段：

- `date`
- `symbol`
- `close`

日期格式为 `YYYY-MM-DD`。价格应该使用同一种复权口径，长线回测通常建议前复权或总回报口径。

## Scoring

总分来自四组指标：

- 质量：ROE、ROIC、毛利率、自由现金流率、收入 5 年复合增速、利润 5 年复合增速
- 估值：PE TTM、PB 越低越好，但只在合理区间内计分
- 股东回报：股息率
- 风险：资产负债率越低越好

这个模型是长线分析骨架，不是最终投资结论。A 股实盘研究还要补齐财报披露日期、行业分类、ST/退市样本、复权方式、分红再投资、幸存者偏差和估值分位。
