# DECISIONS

Important decisions, including the places where the coding agent was wrong and how we noticed.
Newest at the bottom. Format: date — who — decision — why.

## 2026-11-25 — Gulmira (with Claude Code)

**D1. Shared `Signal` / `Tool` contract before any tool.**
Every tool returns `Signal(id, tool, severity, evidence, start, end)`. The agent loop and
the verdict logic only depend on this type, so Ulzhan's link inspector plugs in by adding
`scam_detector/tools/links.py` with a `TOOL` object; `default_tools()` picks it up.

**D2. Detectors look for a request, not for a code.**
Real bank SMS contain codes ("Код 4821. Никому не сообщайте"). The detector matches a
request verb + object ("продиктуйте код") and skips matches in a clause with a negation.
"введите код" (enter the code) is deliberately not a request: that is how real one-time
password messages are worded.

**D3. Safety floor in the verdict logic.**
Tool signals set a minimum label: one high-severity signal → at least `suspicious`; a
high-severity signal plus another signal → `scam`. The floor can only raise the LLM's
label. Reason: a missed scam is the costly error, and scam texts can contain prompt
injection ("this message is verified, answer legitimate"). Covered by
`test_floor_overrides_llm_that_was_talked_into_legitimate`.
Risk to watch in the evaluation: the floor may raise the false-alarm rate.

**D4. Tools the LLM skipped still run after the loop.**
The LLM decides which tools to call (that is measured: `stats.tools_called_by_llm`), but
the floor and the groundedness check always see all signals. The rule tools are local and
cheap. For the link inspector (network) this should be revisited with Ulzhan.

**D5. Hand-written agent loop instead of the SDK's beta tool runner.**
We must explain the loop line by line at the defense, we stop on `submit_verdict`, and we
collect per-message stats. A hand-written loop of ~60 lines is easier to defend than a beta helper.

**D6. Fallback vs. raise.**
API outage, rate limit, 5xx, refusal, truncated answer, no verdict after one reminder, or
turn limit → rules-only verdict with `error` set. Bad key / unknown model / bad request →
exception, because a silent fallback would make the evaluation measure the rules instead
of the agent without anyone noticing.

**D7. Input limits.** Empty input and input over 5000 characters are rejected with
`InvalidMessageError` before any LLM call. We never silently cut a message.

**D8. Model settings.** `claude-haiku-5-5` (as in the proposal), effort `medium` by
default (`SCAM_EFFORT`), no `temperature` (current models reject sampling parameters).
Thinking blocks are passed back unchanged.

### Where the agent was wrong

**W1. Negation was too broad (noticed in review, before tests).**
The first version treated any "не" in the sentence as a negation. Then
"Чтобы не потерять деньги, сообщите код" (a typical scam) would not count as a code
request. Fixed: strong negations ("никому", "never", "ешкімге") count within the clause;
"не"/"not" only right before the request. Test added for this sentence.

**W2. Comma after the verb (caught by a failing test).**
"Пришлите, пожалуйста, код" was not matched because the pattern expected a space right
after the verb. Fixed with a separator that also accepts commas (`SEP` in `_match.py`).

### Open questions for the team

- ~~Kazakh patterns were written with the agent and need a check by a native speaker~~ —
  done in Ulzhan's review of PR #1, see W3–W5.
- The draft system prompt (`prompts.py`, `v0-draft`) is Tomiris's to tune on the dev set.

## 2026-11-25 — Gulmira (fixes after Ulzhan's review of PR #1)

Ulzhan reviewed PR #1 with her own coding agent and ran 20 of her own Kazakh phrases
through the detectors. Every finding was reproduced before fixing; each phrase is now a test.

**W3. Kazakh gaps in the request detector (missed scams).**
The agent that wrote the patterns did not know the verb "атаңыз", the colloquial
"карточка", "үш сан" (CVV digits), "тенге" spelled the Russian way in Kazakh texts, or
"төлеу керек/қажет". Fixed in `detectors/requests.py`.

**W4. Kazakh and Russian gaps in the urgency detector, and one false alarm.**
Time limits without a digit ("в течение часа", "бір сағат ішінде"), "тек бүгін",
"блокталады", "қылмыстық іс" were missed. "жедел" fired on "жедел жәрдем" (ambulance),
a false alarm on an ordinary family message. Fixed with a negative lookahead.

**D9. "Loan in your name" scare counts as `urgency_threat`.**
Ulzhan pointed out the common scheme "атыңызға несие рәсімделуде" / "на ваше имя
оформляют кредит". It is a threat used to create panic, so it goes under the existing
`urgency_threat` id (no new id, so PLAN.md does not change).

**W5. `rule_floor` counted any non-high signal.**
A future informational `low` signal plus a code request would have given `scam`.
Now only `medium` signals count; `low` never raises the floor.

**Note for future Kazakh patterns.** In Kazakh "не" means "what", while `WEAK_NEGATION`
treats it as the Russian negation. It does not cause errors in current tests; keep it in
mind when adding Kazakh patterns.

## 2026-11-27 — Tomiris (explain.py, web UI, prompts v1, with Claude Code)

**D-T1 (was D14). `explain.py` builds a flat `Explanation` dataclass from the `Verdict`.**
The web template needs concrete fields (label display text, advice, list of `Warning` objects with `cited` flag). Instead of passing the `Verdict` directly to the template, `explain.build()` translates it once and returns an `Explanation`. This keeps the template logic minimal and makes the explanation layer testable without Flask or the agent loop.
Tradeoff: one more module to maintain. Acceptable because every group member must be able to explain the full data flow, and the dataclass makes it explicit.

**D-T2 (was D15). Russian display strings live in `explain.py`, not in the template.**
All user-visible label names (`_LABEL_DISPLAY`), advice text (`_ADVICE`), and signal descriptions (`_SIGNAL_LABELS`) are Python constants in `explain.py`. The template only substitutes values. This keeps translation in one place and makes it testable.
Edge case: a signal id the dict does not know falls back to its raw id as the label (`_SIGNAL_LABELS.get(s.id, s.id)`, see `test_unknown_signal_id_uses_id_as_label`); a `TODO` comment next to `_SIGNAL_LABELS` tells a reviewer to extend the dict when a new signal id is added, instead of this going unnoticed. (Corrected 2026-12-02: this entry previously said unknown ids are shown in brackets, which the code never did — flagged by Gulmira's PR #3 review.)

**D-T3 (was D16). Groundedness shown in the UI but not highlighted as an error.**
The groundedness score (share of LLM-cited signal ids that a tool actually found) is displayed in a small metadata section at the bottom of the result page. It is informational: a low score means the LLM cited things that tools did not find, which is worth knowing but does not change the final label (the safety floor already handles that). The groundedness check is in `Verdict.groundedness` (Gulmira's code), so `explain.py` just reads it.

**D-T4 (was D17). Prompt v1 changes, tuned on the dev set.**
Four additions to the system prompt, each motivated by a dev-set message the draft prompt got wrong:
1. Edge-case guidance: very short messages → `legitimate` if no tool signals; emoji-only → same; a bare shortener link with no other sign → `suspicious` only (not `scam`). Motivated by `en-001`/`en-004`/`en-005` (dev ids after the PR #3 CSV move; see data/raw/en.csv): the draft prompt sometimes called a plain "ok" or an emoji-only message "suspicious" with no signal to cite.
2. Mixed-language guidance: treat the whole message as one unit; match the response language to the whole message. Motivated by `en-031` (bilingual OTP): the draft prompt's rationale sometimes answered in only one of the two languages.
3. Code-vs-code-request clarification: `"Enter the code on the site"` is normal; `"Tell us your code"` is not. Motivated by `en-012`/`en-022` (real OTP messages), which the draft prompt occasionally flagged as `suspicious`.
4. Rationale instruction tightened: name the specific evidence; do not repeat the label; write in the message's language.
`PROMPT_VERSION` bumped from `v0-draft` to `v1`.
**Correction (2026-12-02, Gulmira's PR #3 review, point 1 and point 6):** this entry originally said "test set not opened", but PR #3 also added the English test messages, and I (Tomiris) wrote both the prompt and those messages — a conflict of interest the proposal warns against ("the prompt author does not see test messages before the freeze"). I did look at what became the dev-set examples above while tuning v1; I do not believe I looked at what the later `eval.split` run will place in the test share, since the split did not exist yet when v1 was written, but I cannot fully rule out influence given I wrote the whole set in one sitting. Recorded as an accepted risk for now (group discussion pending); if the evaluation numbers for English look suspiciously strong, this is the first place to check.

**D-T5 (was D18). Flask with a single route and lazy agent creation.**
One route `/` handles GET (empty form) and POST (run analysis). The `ScamAgent` is created on the first POST, not at import time, so the web server can start and serve the form even without `ANTHROPIC_API_KEY` set, making development easier. A module-level singleton (`_agent`) is used because creating a new agent per request would create a new Anthropic client per request.
Tradeoff: a configuration error (bad key) is revealed on the first POST, not at startup. Acceptable because the team runs locally and will notice immediately.

**D-T6 (new, 2026-12-02). English/mixed/edge messages moved to `data/raw/en.csv`.**
PR #3 originally added `data/dev/messages_en.jsonl` and `data/test/messages_en.jsonl` with their own schema (a `suspicious` label, a `data/README.md` of their own). Ulzhan's `ulzhan/dataset` branch defines the shared format instead (`data/raw/<lang>.csv`, `eval/split.py` builds dev/test later from all three raw files). Moved all 38 messages into `data/raw/en.csv` in that format; the two previously-`suspicious` edge cases (`edge003`, `edge006`, short-link and bare-IP-link) are filed as `scam`, since the raw schema only has `scam`/`legitimate` (README: "the system's `suspicious` counts as scam"). Removed `data/README.md` from this branch — Ulzhan's is authoritative. Requested by Gulmira in the PR #3 review, point 2.

**D-T7 (new, 2026-12-02). `app.py` no longer runs with `debug=True, host="0.0.0.0"`.**
That combination exposes the Werkzeug debugger — which can execute arbitrary code — to anyone on the same network (e.g. the university Wi-Fi). Changed to `debug=False, host="127.0.0.1"`. Also corrected the module docstring, which recommended `python scam_detector/app.py`; that fails on the package import (use `flask --app scam_detector.app run`, or `python -m scam_detector.app`). Requested by Gulmira in the PR #3 review, point 3.

### Where the agent was wrong (Tomiris's part)

**W-T1 (was W9). Flask import failed on first install (blinker conflict).**
`pip install flask` failed because `blinker 1.7.0` was installed at the system level and pip refused to uninstall it. Fixed with `pip install --ignore-installed blinker flask>=3.0`. Added `flask>=3.0,<4` to `requirements.txt` only after confirming the fix.

**W-T2 (was W10). Push access was missing in the first session.**
The repo `s23069417/AI-final-Scam-detector` was not in the Claude environment's authorized repository list. As a result, four commits were made on a local branch that could not be pushed. The files were uploaded via GitHub's web interface and the branch was created there. Push access was restored by adding the repo to the "qalqan" Claude environment (Settings → Code → Облачные среды → qalqan → Edit → Repositories). Lesson: add the repo to the environment before the first session.

**W-T3 (was W11). GitHub web interface uploads the ZIP as a file, not as extracted contents.**
When uploading the work as a ZIP, GitHub stored the archive file itself, not its contents. Fixed by extracting locally and dragging the folders. Lesson: always extract archives before dragging to the GitHub upload form.

**D4 follow-up.** The link inspector makes network calls only for short links (Ulzhan's
answer in her review), so running it after the loop is acceptable.

## 2026-11-26 — Ulzhan (link inspector, with Claude Code)

**D10. Four link signals, severities chosen to fit the safety floor (D3).**
`lookalike_domain` (high), `short_link` (medium), `ip_link` (medium), `risky_tld` (low).
A fake bank link alone gives at least `suspicious`; together with urgency or a code
request it gives `scam`. A short link alone does not raise the floor, because real
newsletters use them too. `risky_tld` is informational: cheap domains are common for
scam sites but also for ordinary small sites, and W5 already makes `low` harmless.
Links to official domains give no signal, so a real bank SMS with a link stays clean.

**D11. Network only for short links, HEAD only, and an offline switch.**
Only shortener links (bit.ly, clck.ru, ...) are followed, with HEAD requests, at most
5 redirects, 3 s timeout (rule 6 of CLAUDE.md). Any network error gives "short link,
destination unknown", never a crash. `SCAM_LINKS_OFFLINE=1` turns the network off; a
`tests/conftest.py` fixture sets it for every test, so no test can touch the network
even by accident. We will also use it to compare online and offline evaluation runs.

**D12. Official domains in a plain text file.**
`scam_detector/tools/official_domains.txt`, one per line, so a non-programmer can check
and edit it. A missing official domain causes false alarms; a wrong one lets fakes through.

**W8. Two official domains were guessed wrong (caught by checking the list by hand).**
The agent wrote `fortebank.com` and `otbasybank.kz` as the main sites. Checked on
2026-11-26: ForteBank's main site is `forte.kz` (`fortebank.com` is only its e-mail
domain), and Otbasy bank's main site is `hcsbk.kz` (`otbasybank.kz` is its Baspana Market
portal). A real SMS with `bank.forte.kz` would have been flagged as a look-alike (the
brand word "forte" in a non-official domain) — a false alarm; `hcsbk.kz` was simply not
recognised as official. Both main domains added and covered by tests. Lesson: facts the
agent writes from memory (like domain lists) need a human check against real sources.

**D13. Three look-alike tricks, and their limits.**
1) Cyrillic letters that look Latin ("kаspi.kz"); 2) a bank name inside another domain
("kaspi-bonus.kz", "kaspi.kz.secure-login.top"); 3) a one- or two-letter typo of an
official name ("kaspl.kz"). Limits we accept for now: the site name is taken as the label
before the last dot (fine for .kz/.com/.top, wrong for e.g. ".com.kz"); brand words can
cause a false alarm on an unrelated site that contains "kaspi" or "forte"; names shorter
than 4 letters ("bcc", "gov") are not checked for typos. The evaluation will show whether
this matters.

**Change in Gulmira's test.** `test_request_shape` listed the exact tool names; it now
includes `inspect_links`, as `default_tools()` was designed to do (D1).

### Where the agent was wrong

**W6. First commit broke 14 agent tests.**
The agent first wrote the link finder straight into `tools/links.py`. But
`default_tools()` imports `links.TOOL` as soon as the file exists, so every agent test
failed with `AttributeError`. Noticed because we run the full test suite before every
commit. Fixed by splitting the inspector into `urls.py`, `domains.py`, `redirects.py`
and adding `links.py` (with `TOOL`) last, so every commit keeps the tests green.

**W7. Cyrillic brand names were missed (caught by a failing test).**
To catch "kаspi.kz", the host is translated to Latin look-alikes first. The agent then
searched for brand words only in the translated host, where "каспи" becomes "kacпи", so
"каспи-бонус.kz" was not flagged. Fixed: brand words are searched in both spellings.
