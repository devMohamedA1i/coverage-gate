# qa-coverage-gate

Parses `coverage.py` XML/JSON reports to enforce overall line/branch thresholds and diff-only coverage on changed lines. Written in Python for property testing, fuzzing, and load simulation, it runs locally and its test suite is fully testable offline.

## Problem

Coverage gates should fail on uncovered changes, not just global averages. This tool parses both report formats and gates overall plus diff coverage.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Gate a coverage XML report:

```bash
qa-coverage-gate coverage.xml --min-line 0.9 --min-branch 0.8 --json
```

3. With diff coverage:

```bash
qa-coverage-gate coverage.xml --changed-lines changed.json
```

## Architecture

XML parsing reads per-line hits and branch condition percentages; JSON parsing maps executed/missing sets. Diff coverage intersects changed line numbers with executable lines from the report.

## Usage

```python
from qa_coverage_gate import load_report, gate_report

report = gate_report(load_report("coverage.xml"), min_line=0.9)
print(report["ok"])
```

CLI flags: positional `report`, `--min-line`, `--min-branch`, `--changed-lines PATH`, and `--json`. Exit `1` when the gate fails.

## License

Apache-2.0. See [LICENSE](LICENSE).
