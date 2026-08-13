from pathlib import Path

from ashare_longterm import cli


def test_fetch_akshare_cli_passes_arguments(monkeypatch, tmp_path, capsys):
    calls = []

    def fake_fetch_akshare_dataset(**kwargs):
        calls.append(kwargs)

        class Report:
            fundamentals_path = tmp_path / "fundamentals.csv"
            prices_path = tmp_path / "prices.csv"
            report_path = tmp_path / "fetch_report.txt"
            warnings = ["financial defaults used"]

        return Report()

    monkeypatch.setattr(cli, "fetch_akshare_dataset", fake_fetch_akshare_dataset)

    exit_code = cli.main(
        [
            "fetch-akshare",
            "--symbols",
            "600519,000333",
            "--start-date",
            "20250101",
            "--end-date",
            "20250103",
            "--out-dir",
            str(tmp_path),
            "--adjust",
            "hfq",
        ]
    )

    output = capsys.readouterr().out

    assert exit_code == 0
    assert calls == [
        {
            "symbols": ["600519", "000333"],
            "start_date": "20250101",
            "end_date": "20250103",
            "out_dir": tmp_path,
            "adjust": "hfq",
        }
    ]
    assert "fundamentals=" in output
    assert "warning=financial defaults used" in output


def test_fetch_akshare_cli_reports_source_errors(monkeypatch, tmp_path, capsys):
    def fake_fetch_akshare_dataset(**kwargs):
        raise RuntimeError("AKShare spot table fetch failed: remote closed")

    monkeypatch.setattr(cli, "fetch_akshare_dataset", fake_fetch_akshare_dataset)

    exit_code = cli.main(
        [
            "fetch-akshare",
            "--symbols",
            "600519",
            "--start-date",
            "20250101",
            "--end-date",
            "20250103",
            "--out-dir",
            str(tmp_path),
        ]
    )

    captured = capsys.readouterr()

    assert exit_code == 2
    assert "AKShare spot table fetch failed" in captured.err


def test_analyze_cli_writes_overall_analysis_table(tmp_path, capsys):
    fundamentals = tmp_path / "fundamentals.csv"
    prices = tmp_path / "prices.csv"
    output = tmp_path / "analysis.csv"
    fundamentals.write_text(
        "symbol,name,roe,roic,gross_margin,debt_to_asset,revenue_cagr_5y,profit_cagr_5y,dividend_yield,pe_ttm,pb,fcf_margin\n"
        "600000.SH,Durable,0.18,0.16,0.42,0.35,0.12,0.14,0.035,18,2.2,0.10\n",
        encoding="utf-8",
    )
    prices.write_text(
        "date,symbol,close\n"
        "2025-01-01,600000.SH,10\n"
        "2025-04-01,600000.SH,12\n",
        encoding="utf-8",
    )

    exit_code = cli.main(["analyze", str(fundamentals), str(prices), "--out", str(output), "--top", "1"])

    captured = capsys.readouterr()

    assert exit_code == 0
    assert output.exists()
    assert "analysis=" in captured.out
    assert "period_return_pct" in output.read_text(encoding="utf-8")
