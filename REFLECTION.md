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

I delegated almost all of the writing to Claude Code: the first PLAN and CLAUDE.md, the agent
loop (`agent.py`), the verdict logic (`verdict.py`), the request and urgency detectors, their
tests, my part of the README, the log extracts, and the checks behind my pull request reviews.
I kept the decisions and the data: what each part should do, every "yes" before a commit,
push or approval, my own messages and the labels in `ru.csv`, the second check of the Kazakh
and English test labels, and my scores for the 20 explanations. I did not let the agent
decide labels or read the test texts. When I wanted the articles the agent had found marked
as written by me, it refused, and we recorded the honest `origin` instead (D-G2): accuracy is
reported per origin, so a false origin would have made those numbers wrong.

### Where the agent was wrong, and how I noticed

Small code mistakes were caught by tests and reviews: negation that was too broad (W1), a
comma after the verb (W2), a floor rule that counted the wrong signals (W5). The serious ones
were about safety, not code: the agent printed part of the test set (W-G1), was shown seven
Kazakh messages when a GitHub page scrolled to the data file (W-G4), and once printed my API
key in the chat (W-G2). I noticed them because the agent said so itself; I revoked the key
the same day. An old library in Anaconda looked like a network failure (W-G3), which is
why the fallback now names the real cause (D-G1). The test run showed two limits of my
detectors: one missed scam with no known pattern (`ru-032`) and a "transfer done" bank
notice taken for a transfer request (`en-019`).

### What I would do differently

Reacting quickly to the leaks was right, but the leaks should not have happened. Next time an
API key never enters the agent's context (it goes into `.env` through a hidden prompt, as we
did in the end), and the test data is closed to the agent until it is explicitly allowed;
the dev/test split comes before anyone, agents included, looks at the data. I would also
agree on the data format and decision numbering with the group at the start, not after
conflicts, and ask the agent for smaller commits that I check one by one.

### What I think of the tools

Claude Code was a big help with little time and weak Russian: it wrote code I can now
explain, and it kept the rules of CLAUDE.md even when I offered to send it test data. GitHub
pull requests with one approval were slow at first, but they caught real errors: my review
of PR #7 found labelled messages in a log before it reached `main`, and my review of PR #3
found evidence that Tomiris's agent had invented (W-T4). The result surprised me: on the test
set the agent was not more accurate than the same model without tools. Its value is that
every warning points to real evidence and a code request is never called safe.

*Written together with Claude Code: the agent made the first draft from DECISIONS.md and the
logs; Gulmira rewrote it in Russian, made the lesson on keys and test data stronger, asked
for concrete review examples, and approved the final English text.*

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
