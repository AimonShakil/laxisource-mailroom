# send.py: the send plan. Check the issue, then one email per subscriber, every placeholder filled.

import json
from datetime import date
from pathlib import Path

from mailroom.issue import Issue, check_issue
from mailroom.subscribers import Subscriber

COMPANY_ADDRESS = "12 Leaf Lane, Portland, OR 97201"
UNSUBSCRIBE_URL = "https://laxisource-mailroom.example/unsubscribe"


def _fill(text: str, placeholder: str, value: str) -> str:
    """Promise: text with value everywhere placeholder was."""
    parts = text.split(placeholder)
    filled = parts[0]
    for part in parts[1:]:
        filled = filled + value + part
    return filled


def email_text(issue: Issue, subscriber: Subscriber) -> str:
    """Promise: the issue body for one subscriber: first name, company address and unsubscribe link filled in."""
    text = issue.personalize(subscriber.first_name)
    text = _fill(text, "{{company_address}}", COMPANY_ADDRESS)
    return _fill(text, "{{unsubscribe_url}}", UNSUBSCRIBE_URL)


def build_plan(issue: Issue, subscribers: list[Subscriber]) -> list[dict[str, str]]:
    """Promise: one entry per subscriber, in file order, with to, subject and text."""
    return [
        {"to": s.email, "subject": issue.subject or "", "text": email_text(issue, s)}
        for s in subscribers
    ]


def plan_json(plan: list[dict[str, str]], run_date: date) -> str:
    """Promise: the plan and its run date as JSON text that people and programs can read."""
    return json.dumps({"run_date": run_date.isoformat(), "emails": plan}, indent=2)


def write_dry_run(issue: Issue, subscribers: list[Subscriber], run_date: date, path: str) -> list[str]:
    """Promise: the issue's problems, and no file written; or [] after writing the plan to `path`."""
    problems = check_issue(issue)
    if problems:
        return problems  # a failing issue never reaches the plan
    plan = build_plan(issue, subscribers)
    Path(path).write_text(plan_json(plan, run_date), encoding="utf-8")
    return []
