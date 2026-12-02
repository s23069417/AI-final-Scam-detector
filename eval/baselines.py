"""The two baselines from PLAN.md section 4, to compare the agent against.

Owner: Ulzhan.

1. keywords:  a message is "scam" if it contains any word from a short list
              of typical scam words. No context, no negation, no LLM.
2. llm_only:  the same LLM as the agent, one request, no tools (added below).

Both are deliberately simple: they show what the agent's tools, safety floor
and loop add on top of "just look for words" and "just ask the model".

The keyword list was written once from general scam-warning vocabulary (codes,
cards, transfers, prizes, blocking, urgency, links) and is NOT tuned on our data:
changing it after seeing results would make the baseline look better or worse on
purpose. See D-U5 in DECISIONS.md.
"""

from __future__ import annotations

import re
from typing import Any, Callable

# Word stems in Russian, Kazakh and English. One match is enough for "scam".
SCAM_KEYWORDS = (
    # codes and passwords
    "код", "пароль", "cvv", "pin", "code", "password", "құпия",
    # cards and accounts
    "карт", "счёт", "счет", "card", "account", "шот",
    # money transfers
    "перевед", "перевест", "переведи", "оплатит", "transfer", "pay ", "аудар", "төле",
    # prizes and bonuses
    "выигр", "приз", "подарок", "бонус", "prize", "won ", "winner", "ұтып", "ұтыс", "сыйлық",
    # blocking and threats
    "заблокир", "блокир", "blocked", "suspended", "бұғат", "кредит", "несие", "штраф", "айыппұл",
    # urgency
    "срочно", "немедленно", "urgent", "immediately", "шұғыл", "дереу",
    # links
    "http", "www.", "bit.ly", "ссылк", "link", "сілтеме",
)

_PATTERN = re.compile("|".join(re.escape(k) for k in SCAM_KEYWORDS), re.IGNORECASE)

Prediction = dict[str, Any]


def keywords_system() -> Callable[[str], Prediction]:
    """Baseline 1: "scam" if any keyword is in the message, otherwise "legitimate"."""

    def predict(text: str) -> Prediction:
        if not text or not text.strip():
            return {"label": "rejected", "error": "The message is empty."}
        found = sorted({m.group().lower() for m in _PATTERN.finditer(text)})
        return {
            "label": "scam" if found else "legitimate",
            "source": "keywords",
            "error": None,
            "keywords_found": found,
            "llm_calls": 0,
        }

    return predict
