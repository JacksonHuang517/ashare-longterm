import argparse
import sys
from pathlib import Path

from ashare_longterm.analysis import build_analysis_rows, write_analysis_csv
from ashare_longterm.akshare_source import fetch_akshare_dataset
from ashare_longterm.backtest import run_equal_weight_backtest
from ashare_longterm.data import load_fundamentals_csv, load_prices_csv
from ashare_longterm.report import build_report
from ashare_longterm.scoring import rank_fundamentals


def _print_screening(results):
    print("rank,symbol,name,total,quality,valuation,dividend,risk,notes")
    for index, item in enumerate(results, start=1):
        notes = ";".join(item.notes)
        print(
            f"{index},{item.symbol},{item.name},{item.total_score:.2f},"
            f"{item.quality_score:.2f},{item.valuation_score:.2f},"
            f"{item.dividend_score:.2f},{item.risk_score:.2f},{notes}"
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A-share long-term screening toolkit")
    subparsers = parser.add_subparsers(dest="command", required=True)

    screen = subparsers.add_parser("screen", help="rank fundamentals by long-term factors")
    screen.add_argument("fundamentals", type=Path)
    screen.add_argument("--top", type=int, default=20)

    backtest = subparsers.add_parser("backtest", help="run an equal-weight low-frequency backtest")
    backtest.add_argument("fundamentals", type=Path)
    backtest.add_argument("prices", type=Path)
    backtest.add_argument("--top", type=int, default=10)
    backtest.add_argument("--initial-cash", type=float, default=100000.0)

    analyze = subparsers.add_parser("analyze", help="write an overall analysis CSV table")
    analyze.add_argument("fundamentals", type=Path)
    analyze.add_argument("prices", type=Path)
    analyze.add_argument("--out", type=Path, default=Path("output/analysis.csv"))
    analyze.add_argument("--top", type=int, default=0, help="limit output rows; 0 means all rows")

    report = subparsers.add_parser("report", help="write an HTML long-term recommendation report")
    report.add_argument("analysis", type=Path)
    report.add_argument("prices", type=Path)
    report.add_argument("--dividends", type=Path, default=Path("data/dividend_summary.csv"))
    report.add_argument("--out", type=Path, default=Path("output/reports/ashare_longterm_recommendations.html"))
    report.add_argument("--summary-md", type=Path, default=Path("output/reports/overall_analysis_table.md"))
    report.add_argument("--top", type=int, default=8)

    fetch_akshare = subparsers.add_parser("fetch-akshare", help="fetch standard CSV files from AKShare")
    fetch_akshare.add_argument("--symbols", required=True, help="comma-separated A-share codes, e.g. 600519,000333")
    fetch_akshare.add_argument("--start-date", required=True, help="YYYYMMDD, e.g. 20250101")
    fetch_akshare.add_argument("--end-date", required=True, help="YYYYMMDD, e.g. 20250701")
    fetch_akshare.add_argument("--out-dir", type=Path, default=Path("data"))
    fetch_akshare.add_argument("--adjust", default="qfq", choices=("qfq", "hfq", ""))

    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "fetch-akshare":
        symbols = [item.strip() for item in args.symbols.split(",") if item.strip()]
        try:
            report = fetch_akshare_dataset(
                symbols=symbols,
                start_date=args.start_date,
                end_date=args.end_date,
                out_dir=args.out_dir,
                adjust=args.adjust,
            )
        except RuntimeError as exc:
            print(f"error={exc}", file=sys.stderr)
            return 2
        print(f"fundamentals={report.fundamentals_path}")
        print(f"prices={report.prices_path}")
        print(f"report={report.report_path}")
        for warning in report.warnings:
            print(f"warning={warning}")
        return 0

    if args.command == "report":
        recommendations = build_report(
            args.analysis,
            args.prices,
            args.dividends,
            args.out,
            limit=args.top,
            markdown_path=args.summary_md,
        )
        print(f"report={args.out}")
        print(f"summary={args.summary_md}")
        print(f"recommendations={len(recommendations)}")
        for item in recommendations:
            print(f"recommendation={item['symbol']},{item['display_name']},{item['recommendation_tier']}")
        return 0

    fundamentals = load_fundamentals_csv(args.fundamentals)
    ranked = rank_fundamentals(fundamentals)

    if args.command == "screen":
        _print_screening(ranked[: args.top])
        return 0

    if args.command == "analyze":
        prices = load_prices_csv(args.prices)
        rows = build_analysis_rows(fundamentals, prices)
        if args.top > 0:
            rows = rows[: args.top]
        write_analysis_csv(args.out, rows)
        print(f"analysis={args.out}")
        print(f"rows={len(rows)}")
        return 0

    prices = load_prices_csv(args.prices)
    report = run_equal_weight_backtest(
        ranked,
        prices,
        top_n=args.top,
        initial_cash=args.initial_cash,
    )
    print(f"selected_symbols={','.join(report.selected_symbols)}")
    print(f"start_value={report.equity_curve[0].portfolio_value:.2f}")
    print(f"end_value={report.equity_curve[-1].portfolio_value:.2f}")
    print(f"total_return={report.total_return:.4f}")
    print(f"annualized_return={report.annualized_return:.4f}")
    print(f"max_drawdown={report.max_drawdown:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
