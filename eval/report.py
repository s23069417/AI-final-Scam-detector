"""Results tables for the README: all systems side by side, on the same messages.

Owner: Ulzhan.

    python -m eval.report --split test            # latest result file of each system
    python -m eval.report --split dev --out report.md
    python -m eval.report a.jsonl b.jsonl          # or name the files yourself

Why "the same messages": a system's quality is measured only on messages where
its LLM gave an answer (D-U6). To compare systems fairly, the tables use only
the messages that every system answered; how many were left out is printed above
the tables. Cost and time are taken from all rows of each file.

The output is Markdown, so it can be pasted into README.md as it is. It holds
numbers only, never message text.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from eval.metrics import by_language, by_origin, compute, no_llm_answer
from eval.run import RESULTS_DIR

SYSTEM_ORDER = ("agent", "llm_only", "keywords")

Results = list[dict[str, Any]]


def load_results(path: Path) -> Results:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def split_name(path: Path) -> str:
    """eval/results/llm_only-test-20261208-101500.jsonl -> "test"."""
    return path.name.rsplit("-", 3)[1]


def system_name(path: Path) -> str:
    """eval/results/llm_only-test-20261208-101500.jsonl -> "llm_only"."""
    return path.name.rsplit("-", 3)[0]


def latest_files(results_dir: Path, split: str) -> dict[str, Path]:
    """The newest result file of each system for one split (file names sort by time)."""
    latest: dict[str, Path] = {}
    for path in sorted(results_dir.glob(f"*-{split}-*.jsonl")):
        latest[system_name(path)] = path  # later names overwrite earlier ones
    return latest


def common_answered_ids(runs: dict[str, Results]) -> set[str]:
    """Ids that every system answered (rows without an LLM answer are left out, D-U6)."""
    answered = [{r["id"] for r in rows if not no_llm_answer(r)} for rows in runs.values()]
    return set.intersection(*answered) if answered else set()


def _pct(value: float | None) -> str:
    return "—" if value is None else f"{value * 100:.1f}%"


def _ordered(runs: dict[str, Results]) -> list[str]:
    known = [s for s in SYSTEM_ORDER if s in runs]
    return known + sorted(s for s in runs if s not in SYSTEM_ORDER)


def build_report(runs: dict[str, Results], split: str) -> str:
    """The Markdown report for several systems run on the same split."""
    if not runs:
        raise ValueError("no result files")
    systems = _ordered(runs)
    common = common_answered_ids(runs)
    total = len({r["id"] for rows in runs.values() for r in rows})
    lines = [
        f"### Results on the {split} set",
        "",
        f"Compared on **{len(common)} of {total}** messages that every system answered "
        f"({total - len(common)} left out: no LLM answer in at least one system, D-U6).",
        "",
        "| system | model / prompt | accuracy | missed scams | false alarms | groundedness "
        "| LLM calls / msg | s / msg | tokens in / out (total) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for name in systems:
        rows = runs[name]
        quality = compute(r for r in rows if r["id"] in common)
        cost = compute(rows)  # cost and time: every row of the file
        versions = ", ".join(cost["prompt_versions"]) or "—"
        lines.append(
            f"| {name} | {versions} | {_pct(quality['accuracy'])} "
            f"| {_pct(quality['missed_scam_rate'])} | {_pct(quality['false_alarm_rate'])} "
            f"| {_pct(quality['groundedness'])} | {cost['llm_calls_per_message'] or 0:.2f} "
            f"| {cost['seconds_per_message'] or 0:.1f} "
            f"| {cost['input_tokens']} / {cost['output_tokens']} |"
        )

    for title, split_by in (("language", by_language), ("origin of the text", by_origin)):
        groups: dict[str, dict[str, dict[str, Any]]] = {
            name: split_by([r for r in runs[name] if r["id"] in common]) for name in systems
        }
        keys = sorted({k for g in groups.values() for k in g})
        lines += [
            "",
            f"Accuracy by {title} (n = messages in the group):",
            "",
            "| " + title + " | n | " + " | ".join(systems) + " |",
            "|---|---|" + "---|" * len(systems),
        ]
        for key in keys:
            n = next((g[key]["messages"] for g in groups.values() if key in g), 0)
            cells = [_pct(groups[s].get(key, {}).get("accuracy")) for s in systems]
            lines.append(f"| {key} | {n} | " + " | ".join(cells) + " |")

    lines += [
        "",
        "Missed scams: scam messages labelled legitimate (the costly error). False alarms: "
        "legitimate messages labelled scam or suspicious. `suspicious` counts as scam.",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m eval.report")
    parser.add_argument("files", nargs="*", type=Path, help="result files; default: latest per system")
    parser.add_argument("--split", choices=("dev", "test"), default="test")
    parser.add_argument("--results", type=Path, default=RESULTS_DIR)
    parser.add_argument("--out", type=Path, help="also write the report to this file")
    args = parser.parse_args(argv)

    files = {system_name(p): p for p in args.files} or latest_files(args.results, args.split)
    if not files:
        print(f"No result files for the {args.split} set in {args.results}", file=sys.stderr)
        return 1
    # The heading names the split the files really come from, not the --split default.
    splits = sorted({split_name(p) for p in files.values()})
    if len(splits) > 1:
        print(f"The files come from different splits: {', '.join(splits)}", file=sys.stderr)
        return 1
    runs = {name: load_results(path) for name, path in files.items()}
    report = build_report(runs, splits[0])
    print("Files: " + ", ".join(p.name for p in files.values()), file=sys.stderr)
    print(report)
    if args.out:
        args.out.write_text(report + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
