# AI Scam Detector

Paste a suspicious SMS, WhatsApp or Telegram message (Russian, Kazakh or English) and get a verdict
(`scam` / `suspicious` / `legitimate`), the warning signs that were found, and advice.
It shows risk signals only; it does not prove fraud.

Group 11, Narxoz University: Kabylkhanova Gulmira, Askar Ulzhan, Nurbolat Tomiris.

> Version 1.0 (13 Dec 2026). How we built it: [PLAN.md](PLAN.md), [DECISIONS.md](DECISIONS.md)
> and the agent logs in [agent-logs/](agent-logs/).

## How it works

An LLM (`claude-haiku-5-5`) runs in a tool-use loop. It decides which checks to run, reads
their results and gives a verdict through a `submit_verdict` tool:

| Tool | What it finds |
|---|---|
| `detect_requests` | requests to share a code / PIN / CVV, to give card data, to transfer money or use a "safe account" |
| `detect_urgency` | time pressure ("срочно", "within 24 hours") and threats ("карта будет заблокирована") |
| `inspect_links` | look-alike bank and government domains ("kaspi-bonus.kz"), short links (followed with HEAD requests only, never opening the page), bare IP links, risky domains (.xyz, .top) |

The verdict logic then combines the LLM's label with the tool signals: signals set a minimum
label (a code request is never "legitimate"), and the LLM may cite only signals a tool really found.
If the API is unavailable, a rules-only verdict is returned.

### One analysis, step by step (`agent.py`)

1. The message is checked: an empty message or one longer than 5000 characters is
   rejected before any LLM call (it is never cut silently).
2. The LLM gets the message, the three tools and a `submit_verdict` tool with a strict schema:
   a label, the ids of the signals that support it, and a short rationale.
3. The LLM calls tools, reads their signals and calls `submit_verdict`. At most 6 LLM calls;
   if it answers with plain text, it is reminded once to give a verdict.
4. Tools the LLM did not call still run after the loop, so the safety floor always sees every
   signal, even if a message talked the LLM out of checking.
5. `verdict.combine()` makes the final label (below). Each verdict also records LLM calls,
   tokens, time and which tools the LLM chose (`stats`).

The loop is written by hand (no SDK tool runner) so that every line can be explained and the
statistics can be collected. Settings: `SCAM_MODEL` (default `claude-haiku-5-5`) and
`SCAM_EFFORT` (default `medium`) in `.env`.

### Safety floor and grounded citations (`verdict.py`)

Every signal has a severity (see PLAN.md). The signals set the lowest label allowed:

| Signals found | Lowest label |
|---|---|
| a high signal (code, card data or money transfer request, look-alike domain) plus another high or medium one | `scam` |
| one high signal, or two different medium ones (urgency, threat, short link, IP link) | `suspicious` |
| anything else (low signals such as a risky domain are only shown) | `legitimate` |

The floor only raises the LLM's label, never lowers it; `raised_by_floor` shows when it did.
Signal ids the LLM cites but no tool found are dropped and counted (`ungrounded_ids`);
`groundedness` is the share of cited ids that are real.

The request and urgency detectors (`detectors/`) understand negation: a bank's own warning
"никому не сообщайте код" is not a code request.

### When the LLM gives no verdict

The agent then answers with rules only (`"source": "rules_fallback"`, label = the safety floor)
and says why in `error`:

| `error` | What happened |
|---|---|
| `api_unavailable: <error type>` | no connection, rate limit or server error (5xx); the type of the cause is kept, e.g. `APIConnectionError from TypeError` (D-G1) |
| `llm_stopped: refusal` / `llm_stopped: max_tokens` | the model refused or ran out of tokens |
| `no_verdict` | only text, even after the reminder |
| `turn_limit` | no verdict within 6 LLM calls |

A wrong key, an unknown model or a bad request are not hidden: they raise an error, so a
broken setup cannot pass as a rules-only evaluation.

## Setup

Requires Python 3.10+ and an Anthropic API key (paid; one full evaluation run costs under $1).

```bash
git clone https://github.com/s23069417/AI-final-Scam-detector.git
cd AI-final-Scam-detector
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then put your ANTHROPIC_API_KEY in .env
```

Use this `.venv`, not the Anaconda base environment: an old Brotli there breaks the API
connection, and the agent then answers with rules only (`"source": "rules_fallback"`).

## Run

```bash
python -m scam_detector "Служба безопасности банка. Срочно продиктуйте код из СМС."
```

The verdict is printed as JSON (`label`, `signals`, `cited`, `rationale`, `stats`).

Web interface (the same agent, with the explanation and advice in Russian):

```bash
flask --app scam_detector.app run --port 5050   # then open http://127.0.0.1:5050
```

On macOS the default port 5000 is taken by AirPlay (Control Center), hence `--port 5050`.

Without `ANTHROPIC_API_KEY` in `.env` the command line stops with
`Could not resolve authentication method`, and the web page shows the same text as
"Unexpected error". A missing key is a setup error, not a reason to answer with rules only
(see "When the LLM gives no verdict" above).

## Tests

```bash
python -m pytest -q
```

Tests use a fake LLM client and never call the real API, so they need no key.
They also never touch the network: `SCAM_LINKS_OFFLINE=1` is set for every test, and the
link inspector then does not follow short links. Set the same variable when running the
product to keep it fully offline.

## Evaluation

Labelled messages and their rules are described in [data/README.md](data/README.md).

```bash
python -m eval.check_data                       # format, personal-data warnings, counts
python -m eval.split                            # once: data/dev (30%) and data/test (70%)
python -m eval.run --split dev --limit 5        # quick try (calls the API, costs money)
python -m eval.run --split dev                  # the agent on the dev set
python -m eval.run --split test --prompts-frozen  # final run, only after the prompt freeze
```

Baselines (PLAN.md): the same command with `--system keywords` (scam if any typical scam
word appears; no API, free) or `--system llm_only` (the agent's model, one request, no
tools, no safety floor). Run all three on the same split to fill the results table.

```bash
python -m eval.report --split test --out results.md   # Markdown tables, latest run of each system
```

`eval.report` puts the three systems side by side on the messages that every system
answered, with accuracy by language and by origin of the text.

`eval.run` prints accuracy, missed-scam rate, false-alarm rate and groundedness (overall and
per language), plus rejected messages, rules-only fallbacks, LLM calls, time and tokens per
message. Per-message results go to `eval/results/*.jsonl` (git-ignored); they contain ids
and labels, never the message text. `suspicious` counts as `scam`, as in PLAN.md.

For rating explanations (PLAN.md: 20 explanations, 0–2, two raters):
`python -m eval.pick_explanations` prints the 20 ids to rate (seed 42, 10 scam + 10
legitimate), and `--explanations` on the agent's run saves what the user would see to
`eval/results/explanations/` (git-ignored: it contains parts of the messages).

## Results

Test set, run once per system on 9 Dec 2026 after the prompt freeze (`--offline`).
Compared on **73 of 73** messages that every system answered (0 left out: no LLM answer in at least one system, D-U6).

| system | model / prompt | accuracy | missed scams | false alarms | groundedness | LLM calls / msg | s / msg | tokens in / out (total) |
|---|---|---|---|---|---|---|---|---|
| agent | claude-haiku-5-5 / v3 | 93.2% | 2.7% | 11.1% | 100.0% | 2.00 | 3.3 | 320255 / 29258 |
| llm_only | claude-haiku-5-5 / baseline-v1 | 93.2% | 0.0% | 13.9% | — | 1.00 | 1.4 | 43156 / 7669 |
| keywords | — | 80.8% | 13.5% | 25.0% | — | 0.00 | 0.0 | 0 / 0 |

Accuracy by language (n = messages in the group):

| language | n | agent | llm_only | keywords |
|---|---|---|---|---|
| en | 21 | 90.5% | 90.5% | 81.0% |
| kk | 23 | 95.7% | 95.7% | 78.3% |
| mixed | 6 | 83.3% | 83.3% | 83.3% |
| ru | 23 | 95.7% | 95.7% | 82.6% |

Accuracy by origin of the text (n = messages in the group):

| origin of the text | n | agent | llm_only | keywords |
|---|---|---|---|---|
| agent_draft | 59 | 93.2% | 91.5% | 79.7% |
| article | 8 | 87.5% | 100.0% | 75.0% |
| human | 6 | 100.0% | 100.0% | 100.0% |

Missed scams: scam messages labelled legitimate (the costly error). False alarms: legitimate messages labelled scam or suspicious. `suspicious` counts as scam.

What the numbers say (details and the error ids in DECISIONS.md, D-U15):

- The agent and the same model without tools (`llm_only`) are **equally accurate** on the
  test set (68 of 73 each). The agent uses about seven times more input tokens and more than
  twice the time. Both are far better than the keyword baseline.
- The agent missed **one** scam (a message quoted from an article in which no tool found a
  signal); `llm_only` missed none. One of the agent's four false alarms was caused by the
  safety floor (a money-transfer request in a legitimate message), the others by the LLM.
- Groundedness is 100%: the agent never cited a warning sign that a tool did not find.
- Explanation quality (20 explanations picked in advance, scale 0–2, two raters working
  separately, D-U16): mean **1.90** (Ulzhan 1.85, Gulmira 1.95); the raters gave the same
  score to 18 of 20 and never differed by more than 1 (Cohen's kappa 0.30, weighted 0.47:
  low only because almost every score is 2, D-U17).
- The test set is small (73 messages; 6 mixed-language, 8 from articles), and 59 of the 73
  were drafted with an AI assistant, so a difference of one or two messages is not a
  conclusion (D-G2). One run; a second run of the same model can differ slightly.

## Project layout

```
scam_detector/
  signals.py         shared Signal / Tool contract
  detectors/         rule-based detectors (requests, urgency)
  tools/             link inspector: urls.py (find links), domains.py (host checks),
                     redirects.py (HEAD-only short-link resolver), links.py (the tool),
                     official_domains.txt (list of official bank / government domains)
  agent.py           the LLM agent loop
  verdict.py         safety floor and grounded citations
  prompts.py         system prompt (v3)
  explain.py         the text the user sees: verdict, warning signs with evidence, advice
  app.py             web interface (Flask)
  templates/         the web page (index.html)
  __main__.py        command line
eval/
  dataset.py         CSV format of the labelled messages and its checks
  check_data.py      python -m eval.check_data
  split.py           fixed, stratified dev/test split
  metrics.py         accuracy, missed scams, false alarms, groundedness, cost
  run.py             python -m eval.run: run a system over dev or test
  baselines.py       keyword baseline and LLM-only baseline
  report.py          python -m eval.report: results tables for the README
  pick_explanations.py  the 20 ids whose explanations are rated
data/                labelled messages (rules in data/README.md)
tests/               pytest tests and the fake client
agent-logs/          extracts of each member's Claude Code sessions
```

## Third-party components

- [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python) (MIT)
- [Flask](https://flask.palletsprojects.com) (BSD-3-Clause)
- [python-dotenv](https://github.com/theskumar/python-dotenv) (BSD-3-Clause)
- [pytest](https://pytest.org) (MIT)
