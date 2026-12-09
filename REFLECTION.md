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

Claude Code did the setup, all Git and GitHub work, all my code (link inspector, `eval/`,
about 300 tests), the test runs, the reviews of my teammates' PRs and, after I missed the
1 December deadline, the drafts of all 33 Kazakh messages (D-U2). I kept the labels (the agent
refused to set them), the checks of test labels and bank domains, the explanation ratings and
the team decisions. Now I would write the Kazakh texts myself: the agent's drafts can sound
artificial, and it wrote them already knowing the detectors' patterns. Git and reviews I would
still give to the agent, but I would read every diff before approving and merging: I
understood too little of what was merged, so the two leaks in our files (test messages in my
logs, the model's rationale in `llm_only`) were found by Gulmira, not by me.

### Where the agent was wrong, and how I noticed

What surprised me most was W8: the agent wrote two bank domains from memory, both wrong. A
broken test shows at once (W6 and W7 were caught by tests); a false fact looks plausible and
passes. Only my check on the banks' websites stopped false alarms on real ForteBank SMS. Tests
check whether a rule works, not whether a fact is true or a text may be shown. The same
happened when the agent filled in reasons for my ratings that I had not given (like W-T4). My
rule now: whatever the agent writes "from memory" or "for me", I check myself.

### What I would do differently

1. Write the Kazakh texts myself and start earlier: the only one of my mistakes that affects
   the results, not just the process.
2. Read every diff myself before approving and merging.
3. Agree in the team, before starting, what data the agent may see and who checks facts.

### What I think of the tools

For this task Claude Code was worth the money: it did the mechanics, so I could spend my time
on data and evaluation, and it kept the project rules (it refused to label from my screenshot
of test texts, W-U1). But it does not replace understanding: sometimes I took "the tests are
green" for understanding, and in the browser I did not always see what it merged. I will use
it for routine work and keep facts, labels, privacy and merging to myself.

The agent we built was not more accurate than the same model without tools (93.2% both,
D-U15), at seven times the input tokens. It even missed one scam that `llm_only` caught
(`ru-032`: the tools found nothing and the model trusted that), so the safety floor protects
only against known schemes such as a code request. It was still worth building for
traceability: every warning sign it names was found by a tool (groundedness 100%). The honest
claim is "the same accuracy plus traceability", not "better".

## Tomiris: explanations, prompts, web interface and English data

### What I delegated, and what I kept for myself

### Where the agent was wrong, and how I noticed

### What I would do differently

### What I think of the tools

## Group conclusion
