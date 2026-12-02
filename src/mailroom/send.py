# send.py: the send plan. Check the issue, then one email per subscriber, every placeholder filled.

import json
from datetime import date
from pathlib import Path

import httpx
from pydantic import BaseModel

from mailroom.issue import Issue, check_issue
from mailroom.subscribers import Subscriber

COMPANY_ADDRESS = "12 Leaf Lane, Portland, OR 97201"
UNSUBSCRIBE_URL = "https://laxisource-mailroom.example/unsubscribe"

DEFAULT_API_URL = "http://localhost:4000"  # the practice server on this computer
SENDER = "mailroom@resend.dev"
PRACTICE_TO = "delivered@resend.dev"  # practice sends never go to a subscriber's own address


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


class SentReply(BaseModel):
    """The body the server sends back with a 200."""

    id: str


class RefusedReply(BaseModel):
    """The body the server sends back when it refuses an email."""

    message: str


def email_payload(entry: dict[str, str]) -> dict[str, object]:
    """Promise: the JSON body for one plan entry, addressed to the practice address."""
    return {"from": SENDER, "to": [PRACTICE_TO], "subject": entry["subject"], "text": entry["text"]}


def send_note(line: int, entry: dict[str, str], status: int, message: str) -> str:
    """Promise: one note for a refused email: its line in the plan, who it was for, the status and why."""
    return "line " + str(line) + "  " + entry["to"] + "  " + str(status) + ": " + message


def should_retry(status: int) -> bool:
    """Promise: True only for a busy server (503). A 4xx is never retried: the same request gets the same answer."""
    return status == 503


def refused_reason(status: int, server_message: str) -> str:
    """Promise: why an email was not sent, chosen on purpose for each status."""
    if status == 404:
        return "the server does not know that email id"
    return server_message  # 422 and the rest: the server's own words say what is wrong


def api_base(value: str | None) -> str:
    """Promise: the API address to use: `value` (from RESEND_API_URL), or the practice server when it is missing or empty."""
    return value or DEFAULT_API_URL


def emails_url(base: str) -> str:
    """Promise: the endpoint that emails are posted to."""
    return base + "/emails"


def no_server_message(base: str) -> str:
    """Promise: one sentence for when nothing answers at `base`: what is wrong and how to start the practice server."""
    return "The practice server is not running at " + base + ". Start it with: npx emulate start --service resend"


def post_email(base: str, payload: dict[str, object]) -> httpx.Response:
    """Promise: the server's response; a busy server (503) is asked once more, never forever."""
    response = httpx.post(emails_url(base), json=payload)
    if should_retry(response.status_code):
        response = httpx.post(emails_url(base), json=payload)
    return response


def refused_message(response: httpx.Response) -> str:
    """Promise: the server's reason for refusing, or its raw text if the body is not the expected shape."""
    try:
        return RefusedReply.model_validate(response.json()).message
    except ValueError:  # not JSON at all, or JSON without a message (ValidationError is a kind of ValueError)
        return response.text


def send_all(plan: list[dict[str, str]], base: str) -> list[str]:
    """Promise: every email in the plan posted once to `base`; one note per email that was not sent, [] if all were.
    Raises httpx.ConnectError when no server is listening."""
    notes: list[str] = []
    i = 0
    while i < len(plan):
        entry = plan[i]
        line = i + 1  # people count from 1, the list counts from 0
        response = post_email(base, email_payload(entry))
        # Check the status before reading the body.
        if response.status_code != 200:
            reason = refused_reason(response.status_code, refused_message(response))
            notes.append(send_note(line, entry, response.status_code, reason))
        else:
            try:
                SentReply.model_validate(response.json())
            except ValueError:
                notes.append(send_note(line, entry, 200, "the reply had no email id: " + response.text))
        i += 1
    return notes
