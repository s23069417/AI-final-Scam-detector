# Tomiris's agent logs (Claude Code)

Three sessions, two different computers:

- `01-2026-11-27-explain-ui-prompts-data.md`: `explain.py`, the Flask web app, prompt v1
  (D-T1–D-T5), the first 38 English/mixed/edge messages, the first push-access problem (W-T2)
- `02-2026-12-02-push-access-decisions.md`: push access restored, decisions D-T1–D-T5 and
  W-T1–W-T3 added to DECISIONS.md, the GitHub web-upload mistake (W-T3)
- `03-2026-12-02-pr3-review-fixes.md`: fixing all 7 points from Gulmira's PR #3 reviews —
  Flask security settings, the move to `data/raw/en.csv`, the decision-numbering rename, and
  catching the agent's fabricated evidence in D-T4 (W-T4)

**Unlike Gulmira's and Ulzhan's logs, these are not machine extracts of a full session
export.** Sessions 01–02 ran in the Claude Code desktop app on a different (Mac) computer
than this one; I do not have that export available here, so those two files are my own
written summary of what happened, not a verbatim transcript. Session 03 ran in this
session (Windows computer) and is likewise a summary I wrote afterwards, not a script
extract — the raw transcript was not saved.

No labelled-message redaction was needed: unlike `ru.csv`/`kk.csv`, all of `data/raw/en.csv`
is `origin: agent_draft`, `labelled_by: Tomiris` — I am the prompt's own author and reviewed
and set every label (see DECISIONS.md, "Team decision (final)"), so there is no held-out
test text I am blind to that could accidentally be exposed here.
