"""Coverage gates over coverage.py XML/JSON reports, including diff coverage."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path


def parse_coverage_xml(text):
    raw = str(text)
    upper = raw.upper()
    if "<!DOCTYPE" in upper or "<!ENTITY" in upper:
        raise ValueError("XML DOCTYPE and ENTITY declarations are not allowed")
    root = ET.fromstring(raw)
    files = {}
    for package in root.iter("package"):
        for cls in package.iter("class"):
            filename = cls.get("filename", "")
            lines = {}
            for line in cls.iter("line"):
                number = int(line.get("number", 0))
                hits = int(line.get("hits", 0))
                branch = line.get("branch") == "true"
                cond = (
                    int(line.get("condition-coverage", "100").split("%")[0])
                    if line.get("condition-coverage")
                    else 100
                )
                lines[number] = {"hits": hits, "branch": branch, "condition_pct": cond}
            files[filename] = lines
    return {
        "format": "xml",
        "files": files,
        "line_rate": float(root.get("line-rate", 0) or 0),
        "branch_rate": float(root.get("branch-rate", 0) or 0),
    }


def parse_coverage_json(text):
    data = json.loads(text)
    files = {}
    for filename, info in (data.get("files") or {}).items():
        executed = set(info.get("executed_lines") or [])
        missing = set(info.get("missing_lines") or [])
        lines = {}
        for number in executed:
            lines[int(number)] = {"hits": 1, "branch": False, "condition_pct": 100}
        for number in missing:
            lines[int(number)] = {"hits": 0, "branch": False, "condition_pct": 100}
        files[filename] = lines
    return {
        "format": "json",
        "files": files,
        "line_rate": float(data.get("totals", {}).get("percent_covered", 0) or 0) / 100,
        "branch_rate": None,
    }


def _file_rates(lines):
    if not lines:
        return 1.0, 1.0
    covered = sum(1 for v in lines.values() if v["hits"] > 0)
    branch_lines = [v for v in lines.values() if v.get("branch")]
    branch_rate = (
        (sum(v.get("condition_pct", 100) for v in branch_lines) / (100 * len(branch_lines)))
        if branch_lines
        else 1.0
    )
    return covered / len(lines), branch_rate


def gate_report(parsed, min_line=0.9, min_branch=0.8, changed_lines=None):
    per_file = {}
    total_lines = covered_lines = 0
    for filename, lines in sorted(parsed.get("files", {}).items()):
        line_rate, branch_rate = _file_rates(lines)
        per_file[filename] = {
            "line_rate": round(line_rate, 6),
            "branch_rate": round(branch_rate, 6),
            "lines": len(lines),
        }
        total_lines += len(lines)
        covered_lines += sum(1 for v in lines.values() if v["hits"] > 0)
    overall_line = covered_lines / total_lines if total_lines else 1.0
    diff_coverage = None
    if changed_lines:
        hits = total = 0
        for filename, numbers in changed_lines.items():
            lines = parsed.get("files", {}).get(filename, {})
            for number in numbers:
                if int(number) in lines:
                    total += 1
                    if lines[int(number)]["hits"] > 0:
                        hits += 1
        diff_coverage = round(hits / total, 6) if total else 1.0
    branch_rates = [v["branch_rate"] for v in per_file.values()]
    overall_branch = sum(branch_rates) / len(branch_rates) if branch_rates else 1.0
    ok = overall_line >= min_line and overall_branch >= min_branch
    if diff_coverage is not None:
        ok = ok and diff_coverage >= min_line
    return {
        "ok": ok,
        "line_rate": round(overall_line, 6),
        "branch_rate": round(overall_branch, 6),
        "diff_coverage": diff_coverage,
        "per_file": per_file,
        "min_line": min_line,
        "min_branch": min_branch,
    }


def load_report(path):
    text = Path(path).read_text(encoding="utf-8")
    if str(path).endswith(".json"):
        return parse_coverage_json(text)
    return parse_coverage_xml(text)
