# resend_send.py: the same send as send_all in src/mailroom/send.py, written with the official resend SDK.
# Run: uv run python notes/resend_send.py   (RESEND_API_URL=http://localhost:4999 ... to send elsewhere)

import os
import time

import resend
from resend.exceptions import ResendError

from mailroom.send import (
    PRACTICE_TO,
    RETRY_WAITS,
    SEND_TIMEOUT,
    SENDER,
    SentReply,
    api_base,
    idempotency_key,
    no_server_message,
    refused_reason,
    send_note,
    should_retry,
)

resend.api_key = "re_practice_not_a_real_key"  # fake: the practice server does not check keys
# The SDK's own default is the REAL server (https://api.resend.com); ours is the practice server.
resend.api_url = api_base(os.environ.get("RESEND_API_URL"))
# The SDK's own deadline is 30 seconds a try; ours is SEND_TIMEOUT.
resend.default_http_client = resend.RequestsClient(timeout=int(SEND_TIMEOUT))


def sdk_params(entry: dict[str, str]) -> resend.Emails.SendParams:
    """Promise: the SDK's params for one plan entry, addressed to the practice address."""
    return {"from": SENDER, "to": [PRACTICE_TO], "subject": entry["subject"], "text": entry["text"]}


def can_succeed_later(error: ResendError) -> bool:
    """Promise: True for no connection or a timeout (the SDK calls both "HttpClientError"), a 429 or a 5xx."""
    return error.error_type == "HttpClientError" or should_retry(int(error.code))


def sdk_post(params: resend.Emails.SendParams, key: str, waits: list[float]) -> resend.Emails.SendResponse:
    """Promise: the server's reply. What can succeed later is tried again after each wait in `waits`
    (so len(waits) + 1 tries in all); any other refusal is raised at once. Every try carries `key`.
    Raises ResendError when the server refuses, or when the last try still fails."""
    options: resend.Emails.SendOptions = {"idempotency_key": key}
    for wait in waits:
        try:
            return resend.Emails.send(params, options)
        except ResendError as error:
            if not can_succeed_later(error):
                raise  # a 4xx: the same request gets the same answer
        time.sleep(wait)
    return resend.Emails.send(params, options)  # the last try: its answer, or its error, is final


def sdk_send_all(plan: list[dict[str, str]], issue: str) -> list[str]:
    """Promise: every email in the plan sent with its idempotency key (from `issue` and the subscriber),
    so running again never sends twice; one note per email that was not sent, [] if all were.
    Raises ResendError (error_type "HttpClientError") when the server never answered."""
    notes: list[str] = []
    i = 0
    while i < len(plan):
        entry = plan[i]
        line = i + 1  # people count from 1, the list counts from 0
        key = idempotency_key(issue, entry["to"])  # the subscriber, not PRACTICE_TO: one key per subscriber
        try:
            reply = sdk_post(sdk_params(entry), key, RETRY_WAITS)
            SentReply.model_validate(reply)  # the SDK does not check the reply's shape, so we do
        except ResendError as error:
            if error.error_type == "HttpClientError":
                raise  # no server: the caller says how to start it
            status = int(error.code)
            notes.append(send_note(line, entry, status, refused_reason(status, error.message)))
        except ValueError:
            notes.append(send_note(line, entry, 200, "the reply had no email id"))
        i += 1
    return notes


if __name__ == "__main__":
    plan = [
        {"to": "ana@example.com", "subject": "Hello from the SDK", "text": "One practice email."},
        {"to": "ben@example.com", "subject": "Hello again", "text": "A second practice email."},
    ]
    try:
        notes = sdk_send_all(plan, "sdk-demo")
        print(str(len(plan) - len(notes)) + " sent, " + str(len(notes)) + " not sent")
        for note in notes:
            print(note)
    except ResendError:
        print(no_server_message(resend.api_url))
