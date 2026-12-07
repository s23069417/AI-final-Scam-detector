"""Tests for the results report, on hand-made result files."""

import json
from pathlib import Path

from eval.report import build_report, common_answered_ids, latest_files, main, system_name


def row(id_, gold, label, lang="kk", origin="agent_draft", **extra):
    return {"id": id_, "lang": lang, "origin": origin, "gold": gold, "label": label, **extra}


def runs():
    return {
        "agent": [
            row("a", "scam", "scam", source="agent", llm_calls=2, model="m", prompt_version="v3"),
            row("b", "legitimate", "legitimate", source="agent", llm_calls=2),
            row("c", "scam", "scam", source="rules_fallback", error="api_unavailable: X"),
        ],
        "keywords": [
            row("a", "scam", "scam", source="keywords"),
            row("b", "legitimate", "scam", source="keywords"),
            row("c", "scam", "legitimate", source="keywords"),
        ],
    }


def test_system_name():
    assert system_name(Path("eval/results/llm_only-test-20261208-101500.jsonl")) == "llm_only"
    assert system_name(Path("agent-dev-20261202-150541.jsonl")) == "agent"


def test_common_ids_leave_out_rows_without_llm_answer():
    assert common_answered_ids(runs()) == {"a", "b"}


def test_report_compares_on_common_messages():
    report = build_report(runs(), "test")
    assert "**2 of 3**" in report
    lines = report.splitlines()
    agent = next(l for l in lines if l.startswith("| agent |"))
    keywords = next(l for l in lines if l.startswith("| keywords |"))
    assert "100.0%" in agent  # a and b correct
    assert "| m / v3 |" in agent
    assert "50.0%" in keywords  # on a and b only; c is left out for every system
    assert "| language | n | agent | keywords |" in report
    assert "| origin of the text | n | agent | keywords |" in report


def test_latest_file_per_system(tmp_path):
    for name in ("agent-test-20261208-090000", "agent-test-20261208-100000",
                 "keywords-test-20261208-090000", "agent-dev-20261209-000000"):
        (tmp_path / f"{name}.jsonl").write_text("", encoding="utf-8")
    files = latest_files(tmp_path, "test")
    assert {k: v.name for k, v in files.items()} == {
        "agent": "agent-test-20261208-100000.jsonl",
        "keywords": "keywords-test-20261208-090000.jsonl",
    }


def test_command_line_writes_markdown(tmp_path, capsys):
    for name, rows in runs().items():
        path = tmp_path / f"{name}-dev-20261202-150000.jsonl"
        path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    out = tmp_path / "report.md"
    assert main(["--split", "dev", "--results", str(tmp_path), "--out", str(out)]) == 0
    assert "### Results on the dev set" in out.read_text(encoding="utf-8")
    assert "| agent |" in capsys.readouterr().out


def test_command_line_without_files(tmp_path):
    assert main(["--split", "test", "--results", str(tmp_path)]) == 1


def test_heading_takes_the_split_from_the_file_names(tmp_path, capsys):
    paths = []
    for name, rows in runs().items():
        path = tmp_path / f"{name}-dev-20261202-150000.jsonl"
        path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        paths.append(str(path))
    assert main(paths) == 0  # --split is left at its default, "test"
    out = capsys.readouterr().out
    assert "### Results on the dev set" in out
    assert "tokens in / out (total)" in out


def test_files_from_different_splits_are_refused(tmp_path):
    a = tmp_path / "agent-dev-20261202-150000.jsonl"
    b = tmp_path / "keywords-test-20261208-150000.jsonl"
    for path in (a, b):
        path.write_text(json.dumps(row("a", "scam", "scam")), encoding="utf-8")
    assert main([str(a), str(b)]) == 1
