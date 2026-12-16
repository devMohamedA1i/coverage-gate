import json

from qa_coverage_gate import gate_report, parse_coverage_json, parse_coverage_xml
from qa_coverage_gate.cli import main

XML = (
    '<coverage line-rate="0.75" branch-rate="0.5">'
    '<packages><package name="pkg"><classes>'
    '<class name="mod.py" filename="mod.py">'
    "<lines>"
    '<line number="1" hits="1" branch="false"/>'
    '<line number="2" hits="0" branch="true" condition-coverage="50% (1/2)"/>'
    '<line number="3" hits="2" branch="false"/>'
    '<line number="4" hits="0" branch="false"/>'
    "</lines></class></classes></package></packages></coverage>"
)

JSON_REPORT = {
    "files": {"mod.py": {"executed_lines": [1, 3], "missing_lines": [2, 4]}},
    "totals": {"percent_covered": 50.0},
}


def test_xml_gate_and_diff():
    parsed = parse_coverage_xml(XML)
    report = gate_report(parsed, min_line=0.5, min_branch=0.5, changed_lines={"mod.py": [1, 2]})
    assert report["line_rate"] == 0.5
    assert report["diff_coverage"] == 0.5
    assert report["ok"] is True
    strict = gate_report(parsed, min_line=0.9)
    assert strict["ok"] is False


def test_json_parse_and_cli(tmp_path, capsys):
    parsed = parse_coverage_json(json.dumps(JSON_REPORT))
    assert parsed["files"]["mod.py"][1]["hits"] == 1
    report_file = tmp_path / "cov.xml"
    report_file.write_text(XML)
    assert main([str(report_file), "--min-line", "0.4", "--min-branch", "0.4", "--json"]) == 0
    assert '"line_rate": 0.5' in capsys.readouterr().out
