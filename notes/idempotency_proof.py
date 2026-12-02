# idempotency_proof.py: our post_email against the practice server, with one idempotency key.
# Run: uv run python notes/idempotency_proof.py   (the practice server must be running on localhost:4000)

import httpx

from mailroom.send import PRACTICE_TO, RETRY_WAITS, SENDER, idempotency_key, post_email

BASE = "http://localhost:4000"
KEY = idempotency_key("proof", "ayesha@example.com")
SUBJECT_A = "Idempotency proof A"
SUBJECT_B = "Idempotency proof B"


def payload(subject: str) -> dict[str, object]:
    return {"from": SENDER, "to": [PRACTICE_TO], "subject": subject, "text": "Hi Ayesha, one practice email."}


def emails_with_subject(subject: str) -> int:
    listed = httpx.get(BASE + "/emails?limit=100").json()
    count = 0
    for email in listed["data"]:
        if email["subject"] == subject:
            count += 1
    return count


print("key: " + KEY)
first = post_email(BASE, payload(SUBJECT_A), KEY, RETRY_WAITS)
print("send 1, subject A: " + str(first.status_code) + " " + first.text)
second = post_email(BASE, payload(SUBJECT_A), KEY, RETRY_WAITS)
print("send 2, subject A: " + str(second.status_code) + " " + second.text)
print("emails on the server with subject A: " + str(emails_with_subject(SUBJECT_A)))
third = post_email(BASE, payload(SUBJECT_B), KEY, RETRY_WAITS)
print("send 3, subject B: " + str(third.status_code) + " " + third.text)
print("emails on the server with subject B: " + str(emails_with_subject(SUBJECT_B)))
