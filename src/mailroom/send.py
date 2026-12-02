# send.py: the send plan. Check the issue, then one email per subscriber, every placeholder filled.

import json
import time
from dataclasses import dataclass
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
SEND_TIMEOUT = 5.0  # seconds: the deadline for each try
RETRY_WAITS = [1.0, 2.0]  # seconds to wait before try 2 and try 3: at most 3 tries, each wait longer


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
    """Promise: True only for what can succeed later: a 429 (too many requests) or a 5xx (server trouble).
    Any other 4xx is never retried: the same request gets the same answer."""
    return status == 429 or (status >= 500 and status <= 599)


def issue_name(issue_path: str) -> str:
    """Promise: the issue's file name without its folder or .md ("issues/issue-01.md" gives "issue-01")."""
    return Path(issue_path).stem


def idempotency_key(issue: str, email: str) -> str:
    """Promise: the same key every time for the same issue and recipient, so a repeated send is sent once."""
    return issue + "/" + email


def send_headers(key: str) -> dict[str, str]:
    """Promise: the headers for one send, with its idempotency key."""
    return {"Idempotency-Key": key}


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


def timeout_message(base: str) -> str:
    """Promise: one sentence for when the server never answered in time: what is wrong and what to do next."""
    tries = str(len(RETRY_WAITS) + 1)
    seconds = str(int(SEND_TIMEOUT))
    return (
        "The server at " + base + " did not answer within " + seconds + " seconds, " + tries + " times. "
        "Check that it is running and try again."
    )


def _post_once(base: str, payload: dict[str, object], key: str) -> httpx.Response:
    return httpx.post(emails_url(base), json=payload, headers=send_headers(key), timeout=SEND_TIMEOUT)


def post_email(base: str, payload: dict[str, object], key: str, waits: list[float]) -> httpx.Response:
    """Promise: the server's response. No connection, a timeout, a 429 or a 5xx is tried again after
    each wait in `waits` (so len(waits) + 1 tries in all); any other answer is returned at once.
    Raises httpx.ConnectError or httpx.TimeoutException when the last try fails that way."""
    for wait in waits:
        try:
            response = _post_once(base, payload, key)
            if not should_retry(response.status_code):
                return response
        except httpx.ConnectError:
            pass  # not silent: the last try below raises it if the server never comes back
        except httpx.TimeoutException:
            pass  # same: the last try raises it
        time.sleep(wait)
    return _post_once(base, payload, key)  # the last try: its answer, or its error, is final


def refused_message(response: httpx.Response) -> str:
    """Promise: the server's reason for refusing, or its raw text if the body is not the expected shape."""
    try:
        return RefusedReply.model_validate(response.json()).message
    except ValueError:  # not JSON at all, or JSON without a message (ValidationError is a kind of ValueError)
        return response.text


@dataclass(frozen=True)
class SendResult:
    """What send_all hands back: a note per email that was not sent, and one record per email for sent.json."""

    notes: list[str]
    sent: list[dict[str, str | int]]  # {"id": ..., "to": ..., "status": ...}, in plan order


def sent_record(email_id: str, to: str, status: int) -> dict[str, str | int]:
    """Promise: one entry of sent.json: the email's id ("" when none came back), its subscriber and the status."""
    return {"id": email_id, "to": to, "status": status}


def sent_json(sent: list[dict[str, str | int]]) -> str:
    """Promise: the send records as JSON text that people and programs can read."""
    return json.dumps({"emails": sent}, indent=2)


def send_all(plan: list[dict[str, str]], base: str, issue: str) -> SendResult:
    """Promise: every email in the plan posted to `base` with its idempotency key (from `issue` and the
    subscriber), so running again never sends twice; one note per email that was not sent ([] if all were)
    and one record per email (id, subscriber, status).
    Raises httpx.ConnectError or httpx.TimeoutException when the server never answered."""
    notes: list[str] = []
    sent: list[dict[str, str | int]] = []
    i = 0
    while i < len(plan):
        entry = plan[i]
        line = i + 1  # people count from 1, the list counts from 0
        key = idempotency_key(issue, entry["to"])  # the subscriber, not PRACTICE_TO: one key per subscriber
        response = post_email(base, email_payload(entry), key, RETRY_WAITS)
        email_id = ""
        status = response.status_code
        # Check the status before reading the body.
        if status != 200:
            reason = refused_reason(status, refused_message(response))
            notes.append(send_note(line, entry, status, reason))
        else:
            try:
                email_id = SentReply.model_validate(response.json()).id
            except ValueError:
                notes.append(send_note(line, entry, 200, "the reply had no email id: " + response.text))
                status = 0  # sent.json must not count it as sent: there is no id to prove it
        sent.append(sent_record(email_id, entry["to"], status))
        i += 1
    return SendResult(notes, sent)
