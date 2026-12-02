"""Flask web interface for AI Scam Detector.

Owner: Tomiris.

Run with:
    flask --app scam_detector.app run

("python scam_detector/app.py" does not work: run as a script, the file
can't see the scam_detector package it is part of. Use "python -m
scam_detector.app" if you want to avoid the flask CLI.)

Needs ANTHROPIC_API_KEY in the environment or in a .env file.
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from flask import Flask, render_template, request

from scam_detector.agent import InvalidMessageError, ScamAgent
from scam_detector.explain import build as build_explanation

load_dotenv()

app = Flask(__name__, template_folder="templates")

# Created once per process; reused across requests.
_agent: ScamAgent | None = None


def _get_agent() -> ScamAgent:
    global _agent
    if _agent is None:
        _agent = ScamAgent()
    return _agent


@app.route("/", methods=["GET", "POST"])
def index():
    explanation = None
    message = ""
    input_error: str | None = None

    if request.method == "POST":
        message = request.form.get("message", "")
        try:
            verdict = _get_agent().analyze(message)
            explanation = build_explanation(verdict)
        except InvalidMessageError as exc:
            input_error = str(exc)
        except Exception as exc:
            input_error = f"Unexpected error: {exc}"

    return render_template(
        "index.html",
        message=message,
        explanation=explanation,
        input_error=input_error,
    )


if __name__ == "__main__":
    # debug=False and host=127.0.0.1: debug=True would expose the Werkzeug
    # debugger (arbitrary code execution) to anyone on the same network
    # (Gulmira's PR #3 review).
    app.run(debug=False, host="127.0.0.1", port=5000)
