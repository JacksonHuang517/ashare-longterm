import csv
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional

from ashare_longterm.data import FUNDAMENTAL_COLUMNS, PRICE_COLUMNS


@dataclass(frozen=True)
class FetchReport:
    fundamentals_path: Path
    prices_path: Path
    report_path: Path
    warnings: List[str]


def normalize_symbol(symbol: str) -> str:
    code = symbol.strip().upper()
    if code.endswith(".SH") or code.endswith(".SZ") or code.endswith(".BJ"):
        return code
    if code.startswith(("5", "6", "9")):
        return f"{code}.SH"
    if code.startswith(("0", "2", "3")):
        return f"{code}.SZ"
    if code.startswith(("4", "8")):
        return f"{code}.BJ"
    raise ValueError(f"unsupported A-share symbol: {symbol}")


def _plain_code(symbol: str) -> str:
    return normalize_symbol(symbol).split(".")[0]


def _rows(frame) -> List[dict]:
    return frame.to_dict("records")


def _safe_float(value, default: float = 0.0) -> float:
    if value is None or value == "" or value == "-":
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _percent(value, default: float = 0.0) -> float:
    return _safe_float(value, default * 100) / 100


def _latest_metric(metrics: Iterable[dict], names: Iterable[str]) -> Optional[float]:
    wanted = tuple(names)
    for row in metrics:
        metric_name = str(row.get("metric_name") or row.get("指标") or "")
        if any(name in metric_name for name in wanted):
            return _percent(row.get("value"))
    return None


def _load_financial_metrics(ak_client, plain_code: str, warnings: List[str]) -> dict:
    metrics = {}
    try:
        frame = ak_client.stock_financial_abstract_new_ths(symbol=plain_code, indicator="按年度")
        rows = _rows(frame)
    except Exception as exc:
        warnings.append(f"{plain_code}: financial metrics unavailable: {exc}")
        rows = []

    metric_map = {
        "roe": ("index_weighted_avg_roe", "index_full_diluted_roe", "净资产收益率", "ROE"),
        "gross_margin": ("sale_gross_margin", "销售毛利率", "毛利率"),
        "debt_to_asset": ("assets_debt_ratio", "资产负债率"),
    }
    for field, names in metric_map.items():
        value = _latest_metric(rows, names)
        if value is not None:
            metrics[field] = value

    return metrics


def _load_quote_info(ak_client, plain_code: str, warnings: List[str]) -> dict:
    quote = {"name": plain_code, "pe_ttm": 80.0, "pb": 8.0}

    try:
        info_rows = _rows(ak_client.stock_individual_info_em(symbol=plain_code))
        for row in info_rows:
            item = str(row.get("item") or row.get("项目") or "")
            if any(name in item for name in ("股票简称", "股票名称", "名称")):
                quote["name"] = str(row.get("value") or row.get("值") or plain_code)
                break
    except Exception as exc:
        warnings.append(f"{plain_code}: quote info unavailable: {exc}")

    try:
        bid_rows = _rows(ak_client.stock_bid_ask_em(symbol=plain_code))
        pe_found = False
        pb_found = False
        for row in bid_rows:
            item = str(row.get("item") or row.get("项目") or "")
            value = row.get("value") if "value" in row else row.get("值")
            if "市盈率" in item:
                quote["pe_ttm"] = _safe_float(value, quote["pe_ttm"])
                pe_found = True
            elif "市净率" in item:
                quote["pb"] = _safe_float(value, quote["pb"])
                pb_found = True
        missing = []
        if not pe_found:
            missing.append("pe_ttm")
        if not pb_found:
            missing.append("pb")
        if missing:
            warnings.append(f"{plain_code}: valuation fields missing: {', '.join(missing)}")
    except Exception as exc:
        warnings.append(f"{plain_code}: valuation quote unavailable: {exc}")

    return quote


def _write_csv(path: Path, columns: Iterable[str], rows: Iterable[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(columns))
        writer.writeheader()
        writer.writerows(rows)


def _import_akshare():
    try:
        import akshare as ak
    except ImportError as exc:
        raise RuntimeError("akshare is not installed; run: .venv/bin/python -m pip install -e '.[data]'") from exc
    return ak


def _sina_symbol(symbol: str) -> str:
    normalized = normalize_symbol(symbol)
    code, market = normalized.split(".")
    return f"{market.lower()}{code}"


def _fetch_history_with_retry(ak_client, symbol: str, start_date: str, end_date: str, adjust: str, attempts: int = 3):
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return (
                ak_client.stock_zh_a_hist(
                    symbol=symbol,
                    period="daily",
                    start_date=start_date,
                    end_date=end_date,
                    adjust=adjust,
                ),
                "eastmoney",
            )
        except Exception as exc:
            last_error = exc
            if attempt < attempts:
                time.sleep(0.2)

    try:
        return (
            ak_client.stock_zh_a_daily(
                symbol=_sina_symbol(symbol),
                start_date=start_date,
                end_date=end_date,
                adjust=adjust,
            ),
            "sina",
        )
    except Exception as exc:
        raise RuntimeError(
            f"AKShare historical price fetch failed for {normalize_symbol(symbol)}: "
            f"eastmoney={last_error}; sina={exc}"
        ) from exc


def _history_date(row: dict):
    return row["日期"] if "日期" in row else row["date"]


def _history_close(row: dict):
    return row["收盘"] if "收盘" in row else row["close"]


def fetch_akshare_dataset(
    symbols: Iterable[str],
    start_date: str,
    end_date: str,
    out_dir: Path,
    adjust: str = "qfq",
    ak_client=None,
) -> FetchReport:
    ak = ak_client or _import_akshare()
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    requested = [normalize_symbol(symbol) for symbol in symbols]
    if not requested:
        raise ValueError("at least one symbol is required")

    fundamentals = []
    prices = []
    warnings = []

    for symbol in requested:
        code = _plain_code(symbol)
        quote = _load_quote_info(ak, code, warnings)
        metrics = _load_financial_metrics(ak, code, warnings)
        defaults_used = []
        for field in ("roe", "gross_margin", "debt_to_asset"):
            if field not in metrics:
                defaults_used.append(field)
        if defaults_used:
            warnings.append(f"{code}: default metrics used for {', '.join(defaults_used)}")

        roe = metrics.get("roe", 0.08)
        gross_margin = metrics.get("gross_margin", 0.25)
        debt_to_asset = metrics.get("debt_to_asset", 0.60)
        fundamentals.append(
            {
                "symbol": symbol,
                "name": quote["name"],
                "roe": roe,
                "roic": round(roe * 0.8, 6),
                "gross_margin": gross_margin,
                "debt_to_asset": debt_to_asset,
                "revenue_cagr_5y": 0.0,
                "profit_cagr_5y": 0.0,
                "dividend_yield": 0.0,
                "pe_ttm": quote["pe_ttm"],
                "pb": quote["pb"],
                "fcf_margin": 0.0,
            }
        )

        hist_frame, history_source = _fetch_history_with_retry(ak, code, start_date, end_date, adjust)
        if history_source == "sina":
            warnings.append(f"{code}: used sina history fallback")
        hist_rows = _rows(hist_frame)
        if not hist_rows:
            raise ValueError(f"{symbol} returned no historical prices")
        for row in hist_rows:
            prices.append({"date": _history_date(row), "symbol": symbol, "close": _safe_float(_history_close(row))})

    fundamentals_path = out_path / "fundamentals.csv"
    prices_path = out_path / "prices.csv"
    report_path = out_path / "fetch_report.txt"

    _write_csv(fundamentals_path, FUNDAMENTAL_COLUMNS, fundamentals)
    _write_csv(prices_path, PRICE_COLUMNS, sorted(prices, key=lambda row: (row["date"], row["symbol"])))

    with report_path.open("w", encoding="utf-8") as handle:
        handle.write(f"symbols={','.join(requested)}\n")
        handle.write(f"start_date={start_date}\n")
        handle.write(f"end_date={end_date}\n")
        handle.write(f"adjust={adjust}\n")
        if warnings:
            handle.write("warnings:\n")
            for warning in warnings:
                handle.write(f"- {warning}\n")
        else:
            handle.write("warnings=none\n")

    return FetchReport(
        fundamentals_path=fundamentals_path,
        prices_path=prices_path,
        report_path=report_path,
        warnings=warnings,
    )
