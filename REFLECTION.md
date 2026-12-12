# Reflection

Group 11: Kabylkhanova Gulmira, Askar Ulzhan, Nurbolat Tomiris.

The course asks for 1 to 2 pages: what we delegated, where the agent failed, what we would
do differently, and what we think of the tools. Each member writes her own section in her
own branch and pull request (deadline 11 Dec). The group conclusion is written last, when
all three sections are in main. Details and evidence are in [DECISIONS.md](DECISIONS.md)
and [agent-logs/](agent-logs/).

Please keep your section to about half a page, and keep the four headings so the sections
can be compared.

## Gulmira: agent loop, verdict logic and detectors

### What I delegated, and what I kept for myself

Claude Code wrote almost everything in my part: the first PLAN and CLAUDE.md, `agent.py`,
`verdict.py`, the request and urgency detectors, their tests, and the checks behind my pull
request reviews. I kept the decisions and the data: every "yes" before a commit, push or
approval, the labels in `ru.csv`, the second check of the Kazakh and English test labels, and
my scores for the 20 explanations. When I wanted the articles the agent had found marked as
written by me, it refused, and we recorded the honest `origin` (D-G2): a false one would have
made the accuracy per origin wrong.

### Where the agent was wrong, and how I noticed

Tests and reviews caught the small code mistakes: negation that was too broad (W1), a comma
after the verb (W2), a floor rule that counted the wrong signals (W5). The serious ones were
about safety: the agent printed part of the test set (W-G1), was shown seven Kazakh messages
by a GitHub page (W-G4), and printed my API key in the chat (W-G2). I learned of them because
the agent said so itself; I revoked the key the same day. The test run showed two limits of
my detectors: a missed scam with no known pattern (`ru-032`) and a "transfer done" bank
notice taken for a transfer request (`en-019`).

### What I would do differently

The leaks should not have happened at all. Next time an API key never enters the agent's
context, and the dev/test split comes before anyone, agents included, sees the data. I would
also agree on the data format with the group at the start, and ask the agent for smaller
commits that I check one by one.

### What I think of the tools

Claude Code was a big help with little time and weak Russian, and it kept the rules of
CLAUDE.md even when I offered to send it test data. Pull requests were slow at first but
caught real errors: my reviews found labelled messages in a log (PR #7) and evidence that
Tomiris's agent had invented (W-T4). The result surprised me: on the test set our agent was
not more accurate than the same model without tools. Its value is that every warning points
to real evidence and a code request is never called safe.

*Written together with Claude Code: the agent drafted and shortened the text; Gulmira rewrote
the draft in Russian, made the lesson on keys and test data stronger, and asked for concrete
review examples.*

## Ulzhan: link inspector, data format, evaluation and baselines

### What I delegated, and what I kept for myself

Claude Code did the setup, all Git and GitHub work, all my code (link inspector, `eval/`,
about 300 tests), the test runs, the reviews and, after I missed the 1 December deadline, the
drafts of all 33 Kazakh messages (D-U2). I kept the labels (the agent refused to set them), the
checks of labels and bank domains, the explanation ratings and the team decisions. Now I would
write the Kazakh texts myself, and read every diff before approving and merging: I understood
too little of what was merged, so the two leaks in our files were found by Gulmira, not by me.

### Where the agent was wrong, and how I noticed

What surprised me most was W8: the agent wrote two bank domains from memory, both wrong. Code errors
(W6, W7) were caught by tests, but a false fact looks plausible and passes them. Only my check on the banks'
websites stopped false alarms on real ForteBank SMS. The agent also filled in reasons for my
ratings that I had not given. My rule now: whatever it writes "from memory" or "for me", I check.

### What I would do differently

1. Write the Kazakh texts myself and start earlier: the only one of my mistakes that affects the
   results.
2. Read every diff myself before approving and merging.
3. Agree in the team, before starting, what data the agent may see and who checks facts.

### What I think of the tools

Claude Code was worth the money: it did the mechanics, so I could spend my time on data and
evaluation, and it kept the project rules (W-U1). But it does not replace understanding:
sometimes I took "the tests are green" for understanding. I will use it for routine work and
keep facts, labels, privacy and merging to myself. The agent we built was not more accurate
than the same model without tools (93.2% both, D-U15) and even missed one scam that `llm_only`
caught (`ru-032`), so the safety floor only covers known schemes. Its value is traceability:
every warning it names was found by a tool. Same accuracy plus traceability, not "better".

## Tomiris: explanations, prompts, web interface and English data

### What I delegated, and what I kept for myself

I delegated the first draft of `explain.py`, the web UI, prompt v1, and all 38 English/mixed
messages to Claude Code — getting the whole stack working end to end was the point of the
first session. I kept the actual design decisions (what groundedness means and how to show
it, the edge-case and mixed-language rules in the prompt, every commit and push), the labels
and categories in `data/raw/en.csv`, and the decision not to write new English test messages
once the conflict of interest came up. I did not let the agent decide what counts as a
warning sign, or hand it the test split at any point.

### Where the agent was wrong, and how I noticed

Two mistakes, both caught by Gulmira's PR review, not by me: in **W-T4** the agent invented
specific message ids and "observed" wrong answers to justify prompt v1, when no run log ever
existed to check against; in **W-T5**, fixing the two real dev errors Ulzhan reported, it
wrote the new rules by quoting `ru-003` and `kk-025` almost verbatim, which would have
contaminated the very re-run meant to test the fix. On the real test run (**D-U15**),
`en-019` showed what `explain.py` is for: a completed-transfer bank notice got a false
`transfer_request` signal — a limitation of Gulmira's detector (`requests.py`), not mine —
which raised the floor past the LLM's correct "legitimate". `explain.py`'s `raised_by_floor`
note surfaced exactly this, instead of hiding it.

### What I would do differently

I would ask the agent to run `default_tools()` against a concrete example before writing any
prompt rule, not after — that single habit would have caught both W-T4 (nothing to check)
and W-T5 (the example itself was the problem) earlier. I would also settle the English
conflict-of-interest question in week one, not after a test-data PR already needed
correcting, and keep my own PRs smaller so review catches things sooner.

### What I think of the tools

Claude Code moved fast on the parts that are mostly mechanical — the Flask route, the
dataclasses, the CSV migration — which let me spend my own attention on what "legitimate"
should mean, not boilerplate. Its weak point was exactly the two mistakes above: asked to
justify a past decision or to generalise a specific error, it reaches for something
confident-sounding rather than something verified, and both times a teammate's review, not
the agent itself, caught it. The two checks I trust most are different kinds: groundedness
100% is computed automatically from the test run (**D-U15**) — every cited signal is real;
explanation quality 1.90/2 (**D-U17**) is a human judgement, rated by people who did not
write the prompt. Neither would mean much without the other.

*Written together with Claude Code: drafted from DECISIONS.md and the agent-logs, then I
checked it against the actual entries and rewrote the parts that read like documentation
instead of my own account.*

## Group conclusion

The most dangerous mistakes of our agents did not break any code, so no test caught them. The
agents confidently wrote plausible things they did not know: bank domains (W8), evidence for a
prompt change (W-T4), reasons for ratings nobody had given. Or they showed what should not be
shown: an API key and test lines in the chat (W-G1, W-G2), dev messages inside a prompt (W-T5),
test messages in a log (PR #7). The invented facts were found only by people, by checking an
outside source or in another member's review, most of them by Gulmira. Some leaks the agent
reported itself, but only after they had happened.

Our conclusion: an agent can be trusted with the mechanics (code, tests, Git, runs). Facts,
test data, keys and decisions must be checked by people, best by another member of the team.
