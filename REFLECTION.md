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

### Where the agent was wrong, and how I noticed

### What I would do differently

### What I think of the tools

## Ulzhan: link inspector, data format, evaluation and baselines

### What I delegated, and what I kept for myself

### Where the agent was wrong, and how I noticed

### What I would do differently

### What I think of the tools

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
