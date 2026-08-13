# Overall Analysis Table Implementation Plan

> **For agentic workers:** Default to `parallel-dev` when tasks have independent ownership boundaries; otherwise use superpowers:subagent-driven-development (recommended for serial task execution) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an `analyze` command that writes a combined long-term analysis CSV table from fundamentals and prices.

**Architecture:** Create `src/ashare_longterm/analysis.py` for pure table-building logic. Keep CLI file-writing thin in `src/ashare_longterm/cli.py`. Reuse existing CSV loaders and scoring functions.

**Tech Stack:** Python standard library, dataclasses, CSV, pytest.

---

### Task 1: Analysis Module

**Files:**
- Create: `src/ashare_longterm/analysis.py`
- Test: `tests/test_analysis.py`

- [ ] Write failing tests for ranking, period return, action tier, and missing-price quality flags.
- [ ] Run `PYTHONPATH=src .venv/bin/python -m pytest tests/test_analysis.py -q`.
- [ ] Implement `build_analysis_rows` and `write_analysis_csv`.
- [ ] Re-run the analysis tests.

### Task 2: CLI Wiring

**Files:**
- Modify: `src/ashare_longterm/cli.py`
- Test: `tests/test_cli.py`

- [ ] Write failing CLI test for `analyze fundamentals.csv prices.csv --out analysis.csv --top 1`.
- [ ] Run `PYTHONPATH=src .venv/bin/python -m pytest tests/test_cli.py -q`.
- [ ] Add parser arguments and command branch.
- [ ] Re-run CLI tests.

### Task 3: Docs and Smoke

**Files:**
- Modify: `README.md`

- [ ] Document the `analyze` command after fetch/screen/backtest.
- [ ] Run `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv/bin/python -m pytest -q -p no:cacheprovider`.
- [ ] Run `analyze examples/fundamentals.csv examples/prices.csv --out /tmp/analysis.csv --top 3` and inspect the first rows.

### Self-Review

This plan preserves the existing CSV contract and adds one pure reporting layer. No live data fetching or model changes are in scope.
