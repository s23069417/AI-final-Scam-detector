"""Make readable log extracts from a Claude Code session export.

Owner: Ulzhan. Usage:

    python agent-logs/ulzhan/extract_log.py <session>.jsonl agent-logs/ulzhan data/raw/*.csv

Kept: user messages, the agent's replies, and one line per tool call (tool name,
its short description, the command cut to 300 characters).
Removed: tool output, hidden agent reasoning, screenshots (replaced by a note),
text the app inserts (system reminders, CLAUDE.md, skill instructions), e-mail
addresses, local paths, the course registration sheet link, and every line that
contains a piece of a labelled message from the given data files.

Tool output is left out on purpose: it is long, and it can contain data that must
not be published (compare Gulmira's W9 about the test set).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# One file per key part of the session: (file name, title, first user message of the part).
PARTS = [
    ("01-2026-11-26-setup-and-link-inspector.md",
     "Setup, the link inspector, PR #1 and PR #2", None),
    ("02-2026-11-26-data-format.md",
     "Data format, checks and the dev/test split", "Да, начинаем"),
    ("03-2026-12-02-eval-kazakh-data-labels.md",
     "Evaluation runner, PR reviews, Kazakh drafts and labels", "что нам осталось сделать"),
    ("04-2026-12-02-baselines-and-logs.md",
     "Baselines and these logs", "начинай бейзлайны"),
]

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
KEEP_EMAILS = {"noreply@anthropic.com"}
REPO = re.compile(
    r"(?:[A-Za-z]:[\\/]+|/[a-z]/)Users[\\/]+[^\\/\s\"']+[\\/]+Documents[\\/]+AI-final-Scam-detector[\\/]*",
    re.I,
)
LOCAL_PATH = re.compile(r"(?:[A-Za-z]:[\\/]+|/[a-z]/|/)Users[\\/]+[^\s\"'`)]*", re.I)
GOOGLE_DOC = re.compile(r"https://docs\.google\.com/\S+")
SYSTEM_REMINDER = re.compile(r"<(system-reminder)[^>]*>.*?</\1[^>]*>", re.S)
PASTED = re.compile(r"<pasted_content[^>]*>(.*?)</pasted_content[^>]*>", re.S)
CLAUDE_MD = re.compile(
    r"\A\s*Codebase and user instructions are shown below.*?DECISIONS\.md\.\s*", re.S
)
IMAGE_NOTE = re.compile(r"\[Image: source:[^\]]*\]")
SCREENSHOTS = re.compile(r"(?:\*\[screenshot\]\*\s*)+")


def clean(text: str) -> str:
    text = REPO.sub("<repo>/", text)
    text = LOCAL_PATH.sub("<local path>", text)
    text = GOOGLE_DOC.sub("<course sheet link removed>", text)
    return EMAIL.sub(lambda m: m.group() if m.group() in KEEP_EMAILS else "<e-mail>", text)


def quote(match: re.Match) -> str:
    lines = match.group(1).strip().splitlines()
    return "> *Pasted:*\n" + "\n".join("> " + line for line in lines)


def user_text(content) -> str | None:
    if isinstance(content, list):  # screenshots arrive as image blocks next to text
        parts = []
        for block in content:
            if block.get("type") == "text":
                parts.append(block["text"])
            elif block.get("type") == "image":
                parts.append("*[screenshot]*")
        content = "\n".join(parts)
    if not isinstance(content, str):
        return None
    if content.startswith("Base directory for this skill"):
        return "*[the app loaded the claude-api reference skill for the agent]*"
    content = SYSTEM_REMINDER.sub("", content)
    content = CLAUDE_MD.sub("*[the app showed the agent the project's CLAUDE.md]*\n\n", content)
    content = PASTED.sub(quote, content)
    content = IMAGE_NOTE.sub("*[screenshot]*", content)
    content = SCREENSHOTS.sub("*[screenshot]*\n", content)
    content = content.strip()
    if not content or content == "Tool loaded.":
        return None
    return clean(content)


def tool_line(block: dict) -> str:
    name = block.get("name", "?")
    data = block.get("input") or {}
    if name.startswith("mcp__ccd_turn__"):
        return ""  # task-list and wrap-up updates of the app: not useful in a log
    desc = data.get("description") or data.get("action_summary") or ""
    line = f"**Tool: {name}**" + (f" - {desc}" if desc else "")
    command = data.get("command") or data.get("file_path") or data.get("query") or data.get("pattern")
    if command:
        command = str(command)
        if len(command) > 300:
            command = command[:300] + " ...[cut]"
        line += f"\n\n~~~\n{command}\n~~~"
    return clean(line)


def render(export: str) -> list[tuple[str, str]]:
    """(kind, markdown) for every kept message and tool call, in order."""
    rendered = []
    for raw in open(export, encoding="utf-8"):
        try:
            entry = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if entry.get("type") not in ("user", "assistant") or entry.get("isSidechain"):
            continue
        content = (entry.get("message") or {}).get("content")
        if entry["type"] == "user":
            if isinstance(content, list) and all(b.get("type") == "tool_result" for b in content):
                continue  # tool output: left out
            text = user_text(content)
            if text:
                rendered.append(("user", f"### User\n\n{text}"))
            continue
        for block in content or []:
            if block.get("type") == "text" and block.get("text", "").strip():
                rendered.append(("agent", "### Agent\n\n" + clean(block["text"].strip())))
            elif block.get("type") == "tool_use":
                line = tool_line(block)
                if line:
                    rendered.append(("tool", line))
    return rendered


REMOVED = "[message removed]"
WINDOW = 20  # characters; a shared piece this long counts as a copy of the message


def load_data_texts(csv_paths: list[str]) -> list[str]:
    """The message texts of the labelled data files (data/raw/*.csv)."""
    import csv

    texts = []
    for path in csv_paths:
        with open(path, encoding="utf-8-sig", newline="") as f:
            texts += [row["text"].strip() for row in csv.DictReader(f) if row.get("text")]
    return texts


def redact_data_messages(markdown: str, texts: list[str]) -> tuple[str, int]:
    """Replace every line that contains a piece of a labelled message.

    Most of the data becomes the test set, and the logs are public, so no part of
    a labelled message may stay in them (Gulmira's review of PR #7). A line is
    removed when it shares any WINDOW-character piece with a message; this also
    catches messages that are quoted, numbered or cut in a command.
    """
    pieces = {
        text[i:i + WINDOW]
        for text in texts
        for i in range(0, max(1, len(text) - WINDOW + 1), 5)
        if len(text) >= WINDOW
    } | {text for text in texts if len(text) < WINDOW}
    lines, removed = [], 0
    for line in markdown.split("\n"):
        if any(piece in line for piece in pieces):
            prefix = re.match(r"\s*(?:>\s*)?(?:\d+\.\s*)?", line).group()
            lines.append(prefix + REMOVED)
            removed += 1
        else:
            lines.append(line)
    return "\n".join(lines), removed


def main(export: str, out_dir: str, data_files: list[str]) -> None:
    texts = load_data_texts(data_files)
    rendered = render(export)
    starts = []
    for _, _, marker in PARTS:
        if marker is None:
            starts.append(0)
            continue
        starts.append(next(
            i for i, (kind, md) in enumerate(rendered)
            if kind == "user" and md.split("\n", 2)[-1].strip().startswith(marker)
        ))
    starts.append(len(rendered))

    for (filename, title, _), start, end in zip(PARTS, starts, starts[1:]):
        body = "\n\n".join(md for _, md in rendered[start:end])
        body, removed = redact_data_messages(body, texts)
        header = (
            f"# Ulzhan's agent log: {title}\n\n"
            "Extract of one Claude Code session (see README.md in this folder).\n\n"
        )
        (Path(out_dir) / filename).write_text(header + body + "\n", encoding="utf-8")
        print(f"{filename}: {end - start} entries, {removed} lines with data messages removed")


if __name__ == "__main__":
    # extract_log.py <session>.jsonl <out dir> [data/raw/kk.csv data/raw/ru.csv ...]
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
