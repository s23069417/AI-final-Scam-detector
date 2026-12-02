# Agent Session 01 — Tomiris: explain.py, web UI, prompts v1, English data

**Member:** Nurbolat Tomiris  
**Tool:** Claude Code (Claude Sonnet 4.6)  
**Session URL:** https://claude.ai/code/session_01HgWJRTYKRT8AoUELmENrpY  
**Date:** 2026-11-26 - 2026-11-27  
**Branch:** `tomiris/explain` - PR #3

---

## What I asked the agent to do

Build my part of the project (see PLAN.md, row Tomiris):
- `scam_detector/explain.py` - explanation layer
- `tests/test_explain.py` - unit tests for it
- `scam_detector/app.py` - Flask web app
- `scam_detector/templates/index.html` - web template
- `scam_detector/prompts.py` - prompt tuning (v0-draft - v1)
- `data/dev/messages_en.jsonl` - English and edge-case dev messages
- `data/test/messages_en.jsonl` - English and edge-case test messages (held-out)
- `data/README.md` - dataset documentation
- `DECISIONS.md` - decisions D14-D18 and W9-W11

---

## How the session went

### Step 1 - Read the codebase

The agent started by reading `PLAN.md`, `CLAUDE.md`, `signals.py`, `verdict.py`, `agent.py`, `detectors/requests.py`, `detectors/urgency.py`, and `tests/fakes.py`. It asked no questions about the design; all needed context was in those files. The session took about 25 minutes of active work.

### Step 2 - explain.py

The agent proposed a `Warning` dataclass and an `Explanation` dataclass, then wrote `explain.build()`. I confirmed the design fit what the web template would need. The agent noted that `_SIGNAL_LABELS` needed to cover all ids in PLAN.md and wrote entries for all nine.

No design questions came up. The agent flagged one open question itself: should unknown signal ids cause an error or return a placeholder? It chose placeholder with a `TODO` comment, noting that a silent crash in the web UI would be worse than a visible label. I agreed (D15).

### Step 3 - tests/test_explain.py

18 tests covering all the branches in `explain.py`. All passed on the first run. The agent ran `python -m pytest -q` and confirmed 198/198 green before moving to the next module.

### Step 4 - Flask web app

The agent wrote `app.py` and `templates/index.html`. It made a deliberate choice to create the agent lazily (D18), which I confirmed. The template is simple HTML with inline `<style>`; no JavaScript.

Installing Flask failed the first time (W9). The agent diagnosed the error message, found the fix, and updated `requirements.txt` after confirming the fix worked.

### Step 5 - Prompts v1

The agent proposed four additions to the system prompt (D17) and explained each one. I read the diff. No surprises; each change addressed a real edge case. `PROMPT_VERSION` was bumped to `v1`.

### Step 6 - Labelled messages

The agent created 15 dev messages (`data/dev/messages_en.jsonl`) and 23 test messages (`data/test/messages_en.jsonl`) covering English scam/legitimate, edge cases (short messages, emojis, bare shortener links), and mixed Russian/English. It followed rule 5 (no real phone numbers, names, or card numbers: all invented).

I did not open the test file (rule 3).

### Step 7 - Push access issue

The agent could not push: the repo `s23069417/AI-final-Scam-detector` was not in the allowed set. The agent created a ZIP of all new files and guided me through uploading them via GitHub web interface. I made a mistake uploading the ZIP itself instead of extracted contents (W10). The agent explained why and guided me through the correct approach.

After the web upload I added the repo to my Claude environment "qalqan". The next session (session 02) started with push access restored.

---

## Decisions made in this session

| ID | Summary |
|----|---------|
| D14 | `explain.py` builds flat `Explanation` from `Verdict` |
| D15 | Russian display strings in `explain.py`, not the template |
| D16 | Groundedness shown as metadata only |
| D17 | Prompt v1: four additions for edge cases and mixed language |
| D18 | Flask: lazy agent creation, single route |

---

## Mistakes and corrections

| ID | What happened | How it was caught | Fix |
|----|---------------|-------------------|-----|
| W9 | Flask install failed (blinker conflict) | Error message in terminal | `pip install --ignore-installed blinker flask>=3.0` |
| W10 | Uploaded ZIP instead of extracted contents | GitHub showed one `.zip` file | Re-extracted and re-uploaded |
| W11 | Push access missing in first session | `git push` returned 403 | Added repo to Claude environment |

---

## What the agent did without being asked

- Ran the full test suite before each commit attempt.
- Flagged rule 3 when I mentioned the test messages (never opened `data/test/`).
- Added `data/README.md` without being asked.
- Recorded each decision in `DECISIONS.md`.

---

## What I would do differently

- Add the repo to the Claude environment before starting the session.
- Keep Git installed on my machine even for cloud sessions.
