# report.py: after a send, how many emails each group got, and which emails failed.

import json

from pydantic import BaseModel

from mailroom.subscribers import GROUPS, Subscriber


class SentEmail(BaseModel):
    """One entry of outbox/sent.json: what happened to one email."""

    id: str  # the server's email id, "" when the email was not sent
    to: str  # the subscriber the email was for
    status: int  # the server's status code: 200 means sent


class SentFile(BaseModel):
    """The whole of outbox/sent.json."""

    emails: list[SentEmail]


def read_sent(text: str) -> list[SentEmail]:
    """Promise: the emails in sent.json text, each checked by SentEmail.
    Raises ValueError when the text is not JSON or an entry is the wrong shape
    (ValidationError is a kind of ValueError)."""
    return SentFile.model_validate(json.loads(text)).emails


def group_of(email: str, subscribers: list[Subscriber]) -> str:
    """Promise: the group of the subscriber with this email, or "" when no subscriber has it."""
    for subscriber in subscribers:
        if subscriber.email == email:
            return subscriber.group
    return ""


def send_report(sent: list[SentEmail], subscribers: list[Subscriber]) -> list[str]:
    """Promise: one "group: count" line per group (emails sent with a 200), then every failure,
    or "No failures." when there were none."""
    report: list[str] = []
    for group in GROUPS:
        got = [e for e in sent if e.status == 200 and group_of(e.to, subscribers) == group]
        report.append(group + ": " + str(len(got)))
    failures = [e for e in sent if e.status != 200]
    for failure in failures:
        report.append("failed: " + failure.to + " (status " + str(failure.status) + ")")
    if not failures:
        report.append("No failures.")
    return report
