# Spec: `uv run mailroom send` (real send to the practice server)

Status: **agreed. Aimon accepted every suggestion below (2026-12-02).**

## What it does

```bash
uv run mailroom send issues/issue-01.md --run-date 2026-12-07
```

1. Same checks as `--dry-run`: run date, issue file, subscribers file, issue rules.
   Any failure stops with the same sentence and exit code as today, and **sends nothing**.
2. Builds the same plan as `--dry-run` (`build_plan`): one email per subscriber.
3. Sends each email with `httpx.post` to `http://localhost:4000/emails`.
4. Checks each response's **status code before reading the body**.
5. Keeps going after a refused email (collect, do not stop at the first),
   then prints every refused email and a count.

`--dry-run` keeps working exactly as it does now.

## Decisions for Aimon

| # | Question | Claude's suggestion | Aimon's answer |
| - | -------- | ------------------- | -------------- |
| 1 | Who does each email go **to**? Subscribers are `@example.com`; the rules say practice sends go to `@resend.dev`. | Every email goes to `delivered@resend.dev`; the subscriber's own address stays in the plan only | agreed |
| 2 | The **from** address | `mailroom@resend.dev` | agreed |
| 3 | A `200`: what is printed? | Nothing per email; only the count at the end | agreed |
| 4 | A `400` or `422` (the server refused that email): what happens? | One note: line, subscriber email, status, the server's `message`; keep going with the next email | agreed |
| 5 | A `429` or `503` (busy): what happens? | Wait for nothing, try that one email **once** more; if it fails again, it becomes a note | agreed; **changed 2026-12-02**: only a `503` is retried; never retry a 4xx, so a `429` becomes a note |
| 6 | Any other status code | A note with the code; keep going | agreed |
| 7 | Final line | `Sent 24 of 24 emails to localhost:4000 (run date 2026-12-07).` | agreed |
| 8 | Exit code | `0` if all sent; `1` if any email was refused; `2` if the server cannot be reached at all | agreed |
| 9 | Server not running | One sentence: `No mail server at localhost:4000. Start it, then run again.`, exit `2` | agreed; **changed 2026-12-02**: `The practice server is not running at localhost:4000. Start it with: npx emulate start --service resend` |
| 11 | A `404` | A note saying the server does not know that email id | Aimon, 2026-12-02 |
| 10 | API key | Not yet: the practice server does not ask for one. Added later with `os.environ` | agreed |

## How it is built (one module per job, only known concepts)

All in `src/mailroom/send.py`, small and pure where possible:

- `email_payload(entry) -> dict[str, object]`: the JSON body for one email. **Pure**, tested.
- `send_note(line, entry, status, message) -> str`: the note for a refused email. **Pure**, tested.
- `post_email(payload) -> ...`: the one function that calls `httpx.post`. Not unit-tested; checked
  by running against the practice server (14.7: "validate even when tests against a fake pass").

`commands.py` prints the notes and the count, and picks the exit code.

## Test cases (pytest, one per behavior)

| Test | Input | Expected | Whose |
| ---- | ----- | -------- | ----- |
| `test_payload_goes_to_the_practice_address` | first plan entry (Ayesha) | `payload["to"] == ["delivered@resend.dev"]` | Aimon (agreed) |
| `test_payload_keeps_the_subject` | first plan entry | `payload["subject"] == "The Lexisource HR Studio opens Monday"` | Aimon (agreed) |
| `test_payload_text_starts_with_hi_ayesha` | first plan entry | `payload["text"]` starts with `"Hi Ayesha,"` | Aimon (agreed) |
| `test_payload_is_from_mailroom` | first plan entry | `payload["from"] == "mailroom@resend.dev"` | Aimon (agreed) |
| `test_refused_note_names_line_email_status_and_message` | line 3, Priya, `422`, `{"message": "Missing required field: to"}` | `"line 3  priya.raman@example.com  422: Missing required field: to"` | Aimon (agreed) |

## New things this needs (name only, Aimon decides)

- **`httpx.ConnectError`**: the error `httpx.post` raises when no server is listening.
  Needed for decision 9 (caught with `try` / `except`, which you know).
