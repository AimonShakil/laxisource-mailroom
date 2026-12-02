# resend_send.py: the same send as send_all in src/mailroom/send.py, written with the official resend SDK.
# Run: uv run python notes/resend_send.py   (RESEND_API_URL=http://localhost:4999 ... to send elsewhere)

import os

import resend
from resend.exceptions import ResendError

from mailroom.send import (
    PRACTICE_TO,
    SENDER,
    SentReply,
    api_base,
    no_server_message,
    refused_reason,
    send_note,
    should_retry,
)

resend.api_key = "re_practice_not_a_real_key"  # fake: the practice server does not check keys
# The SDK's own default is the REAL server (https://api.resend.com); ours is the practice server.
resend.api_url = api_base(os.environ.get("RESEND_API_URL"))


def sdk_params(entry: dict[str, str]) -> resend.Emails.SendParams:
    """Promise: the SDK's params for one plan entry, addressed to the practice address."""
    return {"from": SENDER, "to": [PRACTICE_TO], "subject": entry["subject"], "text": entry["text"]}


def sdk_post(params: resend.Emails.SendParams) -> resend.Emails.SendResponse:
    """Promise: the server's reply; a busy server (503) is asked once more, never forever.
    Raises ResendError when the server refuses, or when no server is listening."""
    try:
        return resend.Emails.send(params)
    except ResendError as error:
        if not should_retry(int(error.code)):
            raise  # send the same error on, unchanged
    return resend.Emails.send(params)  # the SDK never retries, so the one retry is ours


def sdk_send_all(plan: list[dict[str, str]]) -> list[str]:
    """Promise: every email in the plan sent once; one note per email that was not sent, [] if all were.
    Raises ResendError (error_type "HttpClientError") when no server is listening."""
    notes: list[str] = []
    i = 0
    while i < len(plan):
        entry = plan[i]
        line = i + 1  # people count from 1, the list counts from 0
        try:
            reply = sdk_post(sdk_params(entry))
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
        notes = sdk_send_all(plan)
        print(str(len(plan) - len(notes)) + " sent, " + str(len(notes)) + " not sent")
        for note in notes:
            print(note)
    except ResendError:
        print(no_server_message(resend.api_url))
