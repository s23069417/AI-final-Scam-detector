# Ulzhan's agent logs (Claude Code)

One long Claude Code session (desktop app), split into four key parts:

- `01-2026-11-26-setup-and-link-inspector.md`: installing Git and Python, reading the plan,
  the link inspector in small commits (W6, W7), checking bank domains by hand (W8),
  reviewing and approving PR #1, merging PR #2
- `02-2026-11-26-data-format.md`: the labelled-data format, checks and the fixed dev/test
  split; the decision that the agent does not write evaluation messages (D-U1, D-U2)
- `03-2026-12-02-eval-kazakh-data-labels.md`: evaluation runner and metrics (D-U3, D-U4),
  reviews of PR #4 and PR #5 without printing the logs, the agent drafting the Kazakh
  messages after the deadline (D-U2 changed), the agent refusing to set the labels, and
  Ulzhan setting them
- `04-2026-12-02-baselines-and-logs.md`: the keyword and LLM-only baselines (D-U5) and
  making these logs

These are extracts made by `extract_log.py` from the session export, not full transcripts.
Kept: user messages, agent replies, tool calls (long commands are cut).
Removed: tool output, hidden agent reasoning, screenshots (shown as *[screenshot]*), text
the app inserts (system reminders, CLAUDE.md, skill instructions), e-mail addresses, local
paths and the course registration sheet link. The only phone numbers are the invented
`+7 700 000 00 0x` from the Kazakh drafts.

**Labelled messages are removed.** Most of `data/raw/` becomes the test set, so every line
that shares a 20-character piece with a message in `data/raw/kk.csv` or `data/raw/ru.csv`
is replaced by `[message removed]` (49 lines; after Gulmira's review of PR #7). The longest
piece of any labelled message left in the logs is 20 characters (common phrases such as
"карта заблокирована"). Command used:

    python agent-logs/ulzhan/extract_log.py <export>.jsonl agent-logs/ulzhan data/raw/kk.csv data/raw/ru.csv
