# AI Scam Detector

Paste a suspicious SMS, WhatsApp or Telegram message (Russian, Kazakh or English) and get a verdict
(`scam` / `suspicious` / `legitimate`), the warning signs that were found, and advice.
It shows risk signals only; it does not prove fraud.

Group 11, Narxoz University: Kabylkhanova Gulmira, Askar Ulzhan, Nurbolat Tomiris.

> Work in progress towards v1.0 (code freeze 13 Dec 2026). See [PLAN.md](PLAN.md) and [DECISIONS.md](DECISIONS.md).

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
  prompts.py         system prompt (draft)
  __main__.py        command line
eval/
  dataset.py         CSV format of the labelled messages and its checks
  check_data.py      python -m eval.check_data
  split.py           fixed, stratified dev/test split
  metrics.py         accuracy, missed scams, false alarms, groundedness, cost
  run.py             python -m eval.run: run a system over dev or test
  baselines.py       keyword baseline and LLM-only baseline
  report.py          python -m eval.report: results tables for the README
data/                labelled messages (rules in data/README.md)
tests/               pytest tests and the fake client
```

## Third-party components

- [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python) (MIT)
- [python-dotenv](https://github.com/theskumar/python-dotenv) (BSD-3-Clause)
- [pytest](https://pytest.org) (MIT)
