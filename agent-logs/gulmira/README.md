# Gulmira's agent logs (Claude Code)

One long Claude Code session, split by day (Almaty time):

- `2026-11-25-agent-core.md`: plan, detectors, verdict logic, agent loop, Ulzhan's review of PR #1 and the fixes
- `2026-11-26-merge-and-pr2-review.md`: approval and merge of PR #1, review of PR #2, data format
- `2026-11-27-pr3-review.md`: review of PR #3 and the W9 mistake
- `2026-12-02-logs-key-ru-data-reviews.md`: the first logs, the API key mistake (W-G2) and the
  Brotli error (W-G3), building `ru.csv` (articles found by the agent, Gulmira's own messages,
  the honest `origin` column), reviews and approvals of PR #4 to #12, W-G4
- `2026-12-05-v3-dev-run-label-checks.md`: the dev run with prompt v3 (D-G3, PR #15), the
  second check of the Kazakh and English test labels, the status page for the group
- `2026-12-07-reviews-freeze-logs.md`: reviews of PR #16 to #18 (checked without opening test
  texts), updating PR #15, the prompt freeze message, these logs

These are extracts made by a script from the session export, not full transcripts.
Kept: user messages, agent replies, tool calls (long commands are cut).
Removed: tool output, hidden agent reasoning, screenshots, e-mail addresses, local paths,
and the summaries the app writes when it compacts a long session. Tool output is left out
because it contains part of the held-out test set (see W9 / W-G1 in DECISIONS.md).

The files from 2 December on are made by `make_logs.py`, which reuses Ulzhan's
`agent-logs/ulzhan/extract_log.py`. It also replaces every line that contains a piece of a
labelled message from `data/raw/*.csv` with `[message removed]`, so no test message is
copied into the logs. The script prints only how many lines it removed.

    python agent-logs/gulmira/make_logs.py <session>.jsonl agent-logs/gulmira data/raw/*.csv
