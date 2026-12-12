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

### Where the agent was wrong, and how I noticed

### What I would do differently

### What I think of the tools

## Tomiris: explanations, prompts, web interface and English data

### What I delegated, and what I kept for myself

### Where the agent was wrong, and how I noticed

### What I would do differently

### What I think of the tools

## Group conclusion
