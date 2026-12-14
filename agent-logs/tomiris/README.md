# Tomiris's agent logs (Claude Code)

Three sessions, all on this same computer:

- `01-2026-11-27-explain-ui-prompts-data.md`: `explain.py`, the Flask web app, prompt v1
  (D-T1–D-T5), the first 38 English/mixed/edge messages, the first push-access problem (W-T2)
- `02-2026-12-02-push-access-decisions.md`: push access restored, decisions D-T1–D-T5 and
  W-T1–W-T3 added to DECISIONS.md, the GitHub web-upload mistake (W-T3)
- `03-2026-12-02-pr3-review-fixes.md`: fixing all 7 points from Gulmira's PR #3 reviews —
  Flask security settings, the move to `data/raw/en.csv`, the decision-numbering rename, and
  catching the agent's fabricated evidence in D-T4 (W-T4)

**Correction (2026-12-14):** this file previously said sessions 01–02 ran on a different
(Mac) computer and the export was simply unavailable here. That was wrong. All three
sessions ran on this computer. Sessions 01–02's Claude Code session was not yet connected
to this GitHub repository (W-T2: no push access), so I manually uploaded the finished files
through the GitHub web interface (W-T3) and deleted that local session afterwards, to avoid
confusion with the repository state once the files were already up. No export of it exists
to recover. Session 03's raw transcript likewise was not kept.

**Unlike Gulmira's and Ulzhan's logs, these are not machine extracts of a full session
export.** All three files (01, 02, 03) are my own written summary of what happened,
written afterwards, not a verbatim transcript or a script extract.

No labelled-message redaction was needed: unlike `ru.csv`/`kk.csv`, all of `data/raw/en.csv`
is `origin: agent_draft`, `labelled_by: Tomiris` — I am the prompt's own author and reviewed
and set every label (see DECISIONS.md, "Team decision (final)"), so there is no held-out
test text I am blind to that could accidentally be exposed here.
