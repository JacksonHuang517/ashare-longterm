# AKShare Fetch Implementation Plan

> **For agentic workers:** Default to `parallel-dev` when tasks have independent ownership boundaries; otherwise use superpowers:subagent-driven-development (recommended for serial task execution) or superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a `fetch-akshare` CLI command that creates standard fundamentals and prices CSV files from AKShare for an explicit list of A-share symbols.

**Architecture:** Keep vendor-specific code in `src/ashare_longterm/akshare_source.py`. The CLI calls the adapter, while the scoring and backtest modules continue to read the same CSV schema. Tests use fakes and temporary directories so they do not depend on live AKShare endpoints.

**Tech Stack:** Python 3.9+, standard library CSV/path/date handling, optional `akshare` and `pandas` in the `data` extra, pytest.

---

### Task 1: Adapter Tests

**Files:**
- Create: `tests/test_akshare_source.py`
- Create: `src/ashare_longterm/akshare_source.py`

- [ ] Write failing tests for symbol normalization, CSV generation, and missing-symbol errors.
- [ ] Run `PYTHONPATH=src .venv/bin/python -m pytest tests/test_akshare_source.py -q` and confirm the module is missing.
- [ ] Implement the smallest adapter that passes the fake-AKShare tests.
- [ ] Re-run the adapter tests.

### Task 2: CLI Wiring

**Files:**
- Modify: `src/ashare_longterm/cli.py`
- Test: `tests/test_cli.py`

- [ ] Write a failing CLI test that monkeypatches `fetch_akshare_dataset` and calls `main(["fetch-akshare", ...])`.
- [ ] Run `PYTHONPATH=src .venv/bin/python -m pytest tests/test_cli.py -q` and confirm the command is missing.
- [ ] Add the subcommand and argument parsing.
- [ ] Re-run the CLI test.

### Task 3: Documentation and Verification

**Files:**
- Modify: `README.md`
- Modify: `pyproject.toml`

- [ ] Document `pip install -e '.[data]'` and `fetch-akshare` usage.
- [ ] Ensure `data` extra includes `akshare` and `pandas`.
- [ ] Run the full unit suite.
- [ ] If AKShare installs successfully, run a one-symbol smoke fetch into a temporary output directory.

### Self-Review

The plan keeps live network behavior outside tests and preserves the existing CSV contract. The first implementation deliberately supports explicit symbol lists only; full-market refresh, DuckDB persistence, and Tushare are later features.
