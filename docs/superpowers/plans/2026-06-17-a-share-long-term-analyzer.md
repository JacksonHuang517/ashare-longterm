# A Share Long Term Analyzer Implementation Plan

> **For agentic workers:** Default to `parallel-dev` when tasks have independent ownership boundaries; otherwise use superpowers:subagent-driven-development (recommended for serial task execution) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a local Python project for A-share long-term stock screening and low-frequency backtesting.

**Architecture:** Keep the core engine independent from data vendors. The initial data contract is CSV so scoring and backtesting are deterministic and testable; future AKShare/Tushare adapters can write into the same schema.

**Tech Stack:** Python 3.9+, standard library, pytest for tests, optional pandas/akshare/tushare extras documented for later use.

---

### File Map

- Create: `pyproject.toml` for packaging, CLI entry point, and test config.
- Create: `README.md` with quickstart, schema, and caveats.
- Create: `src/ashare_longterm/__init__.py` for package exports.
- Create: `src/ashare_longterm/models.py` for dataclasses.
- Create: `src/ashare_longterm/data.py` for CSV parsing.
- Create: `src/ashare_longterm/scoring.py` for long-term factor scoring.
- Create: `src/ashare_longterm/backtest.py` for equal-weight rebalance simulation.
- Create: `src/ashare_longterm/cli.py` for `screen` and `backtest` commands.
- Create: `examples/fundamentals.csv` and `examples/prices.csv` for smoke tests.
- Create: `tests/test_scoring.py`, `tests/test_data.py`, and `tests/test_backtest.py`.

### Task 1: Test Core Scoring

- [ ] Write `tests/test_scoring.py` to assert a higher-quality, cheaper company outranks a weaker expensive one.
- [ ] Run `python3 -m pytest tests/test_scoring.py -q` and confirm it fails because the package does not exist.
- [ ] Implement `models.py` and `scoring.py`.
- [ ] Re-run the scoring test and confirm it passes.

### Task 2: Test CSV Loading

- [ ] Write `tests/test_data.py` to load valid fundamentals and reject missing columns.
- [ ] Run `python3 -m pytest tests/test_data.py -q` and confirm it fails before `data.py` exists.
- [ ] Implement `data.py`.
- [ ] Re-run the data test and confirm it passes.

### Task 3: Test Backtesting

- [ ] Write `tests/test_backtest.py` to check equal-weight portfolio value over two rebalance dates.
- [ ] Run `python3 -m pytest tests/test_backtest.py -q` and confirm it fails before `backtest.py` exists.
- [ ] Implement `backtest.py`.
- [ ] Re-run the backtest test and confirm it passes.

### Task 4: CLI and Examples

- [ ] Add `pyproject.toml`, `cli.py`, `README.md`, and example CSV files.
- [ ] Run `python3 -m pytest -q`.
- [ ] Run `python3 -m ashare_longterm.cli screen examples/fundamentals.csv --top 5`.
- [ ] Run `python3 -m ashare_longterm.cli backtest examples/fundamentals.csv examples/prices.csv --top 2`.

### Self-Review

The plan maps each spec requirement to a file and a verification command. It keeps vendor integrations out of the first implementation so tests remain deterministic and future data sources can target the same CSV schema.
