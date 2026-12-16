"""CLI for qa-coverage-gate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import gate_report, load_report


def build_parser():
    p = argparse.ArgumentParser(prog="qa-coverage-gate", description="Enforce coverage thresholds.")
    p.add_argument("report", type=Path)
    p.add_argument("--min-line", type=float, default=0.9)
    p.add_argument("--min-branch", type=float, default=0.8)
    p.add_argument(
        "--changed-lines",
        type=Path,
        default=None,
        help="JSON {file: [line numbers]} for diff coverage",
    )
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        parsed = load_report(args.report)
        changed = (
            json.loads(args.changed_lines.read_text(encoding="utf-8"))
            if args.changed_lines
            else None
        )
        report = gate_report(
            parsed, min_line=args.min_line, min_branch=args.min_branch, changed_lines=changed
        )
        print(
            json.dumps(report, indent=2)
            if args.json
            else f"ok={report['ok']} line={report['line_rate']} "
            f"branch={report['branch_rate']} diff={report['diff_coverage']}"
        )
        return 0 if report["ok"] else 1
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
