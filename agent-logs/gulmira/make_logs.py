"""Make Gulmira's log extracts (one file per day) from the Claude Code session export.

Owner: Gulmira. Usage:

    python agent-logs/gulmira/make_logs.py <session>.jsonl agent-logs/gulmira data/raw/*.csv

It reuses Ulzhan's extractor (agent-logs/ulzhan/extract_log.py): the same rules for what
is kept (user messages, agent replies, one line per tool call) and what is removed (tool
output, hidden reasoning, screenshots, e-mail addresses, local paths, and every line
that contains a piece of a labelled message). Two additions:

- the session is split by day (Almaty time, UTC+5), not by a first message;
- the summaries the app writes when a long session is compacted are left out,
  because they retell the whole earlier conversation.
"""

from __future__ import annotations

import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ulzhan"))
import extract_log as ulzhan  # noqa: E402

ALMATY = datetime.timedelta(hours=5)
DAYS = {
    "2026-12-02": ("2026-12-02-logs-key-ru-data-reviews.md",
                   "agent logs, the API key, ru.csv, PR reviews and approvals"),
    "2026-12-05": ("2026-12-05-v3-dev-run-label-checks.md",
                   "the v3 dev run, test-label checks and the status page"),
    "2026-12-07": ("2026-12-07-reviews-freeze-logs.md",
                   "PR #17 and #18 reviews, updating PR #15, the prompt freeze and these logs"),
}
TMP_PATH = re.compile(r"/(?:private/)?tmp/\S*")
SECRET = re.compile(r"sk-ant-[\w-]+")


def day_of(entry: dict) -> str | None:
    ts = entry.get("timestamp")
    if not ts:
        return None
    moment = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")) + ALMATY
    return moment.date().isoformat()


def extra_clean(text: str) -> str:
    text = TMP_PATH.sub("<scratch>", text)
    text = text.replace("gulmirakabylhanova", "<user>")
    return SECRET.sub("<removed>", text)


def render_by_day(export: str) -> dict[str, list[str]]:
    """Like ulzhan.render, but grouped by day and without compaction summaries."""
    days: dict[str, list[str]] = {}
    for raw in open(export, encoding="utf-8"):
        try:
            entry = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if entry.get("type") not in ("user", "assistant") or entry.get("isSidechain"):
            continue
        if entry.get("isCompactSummary"):
            continue
        day = day_of(entry)
        if day not in DAYS:
            continue
        out = days.setdefault(day, [])
        content = (entry.get("message") or {}).get("content")
        if entry["type"] == "user":
            if isinstance(content, list) and all(b.get("type") == "tool_result" for b in content):
                continue  # tool output: left out
            text = ulzhan.user_text(content)
            if text:
                out.append(f"### User\n\n{extra_clean(text)}")
            continue
        for block in content or []:
            if block.get("type") == "text" and block.get("text", "").strip():
                out.append("### Agent\n\n" + extra_clean(ulzhan.clean(block["text"].strip())))
            elif block.get("type") == "tool_use":
                line = ulzhan.tool_line(block)
                if line:
                    out.append(extra_clean(line))
    return days


def main(export: str, out_dir: str, data_files: list[str]) -> None:
    texts = ulzhan.load_data_texts(data_files)
    for day, entries in sorted(render_by_day(export).items()):
        filename, title = DAYS[day]
        body, removed = ulzhan.redact_data_messages("\n\n".join(entries), texts)
        header = (
            f"# Gulmira's agent log, {day}: {title}\n\n"
            "Extract of one Claude Code session (see README.md in this folder).\n\n"
        )
        (Path(out_dir) / filename).write_text(header + body + "\n", encoding="utf-8")
        print(f"{filename}: {len(entries)} entries, {removed} lines with data messages removed")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
