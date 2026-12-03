from datetime import date
from pathlib import Path

import httpx

from mailroom.checks import (
    check_greeting,
    check_main_link,
    check_preview,
    check_subject,
)
from mailroom.commands import get_option, pick_run_date, subscribers_path
from mailroom.dates import next_send
from mailroom.guard import guard_reasons
from mailroom.issue import check_issue, parse_issue, read_issue
from mailroom.report import SentEmail, read_sent, send_report
from mailroom.savecheck import saved_issue_path
from mailroom.send import (
    RETRY_WAITS,
    api_base,
    build_plan,
    email_payload,
    emails_url,
    idempotency_key,
    issue_name,
    no_server_message,
    post_email,
    refused_reason,
    send_headers,
    send_note,
    should_retry,
    timeout_message,
    write_dry_run,
)
from mailroom.subscribers import (
    Subscriber,
    count_emails,
    count_group,
    count_joined_since,
    import_report,
    list_subscribers,
    parse_subscribers,
    read_subscribers,
    subscriber_summary,
)

LEADS_PATH = "data/subscribers.csv"
SIGNUPS_PATH = "data/new-signups.csv"
RUN_DATE = date(2026, 11, 30)
RUN_ARGS = ["mailroom.py", "next-send", "--run-date", "2026-11-20"]


def test_reading_the_file_gives_subscriber_records() -> None:
    subscribers = read_subscribers(LEADS_PATH).subscribers
    assert type(subscribers[0]) is Subscriber  # Claude's case, confirmed by Aimon


def test_there_are_24_emails() -> None:
    subscribers = read_subscribers(LEADS_PATH).subscribers
    assert count_emails(subscribers) == 24


def test_it_compliance_group_has_8_rows() -> None:
    subscribers = read_subscribers(LEADS_PATH).subscribers
    assert count_group(subscribers, "it-compliance") == 8


def test_list_subscribers_gives_one_line_per_lead() -> None:
    subscribers = read_subscribers(LEADS_PATH).subscribers
    assert len(list_subscribers(subscribers)) == 24


def test_list_subscribers_skips_the_header() -> None:
    subscribers = read_subscribers(LEADS_PATH).subscribers
    assert list_subscribers(subscribers)[0] == "Ayesha Khan <ayesha.khan@example.com>"


def test_summary_shows_total_then_count_per_group() -> None:
    subscribers = read_subscribers(LEADS_PATH).subscribers
    assert subscriber_summary(subscribers) == [
        "Total subscribers: 24",
        "enterprise-chro: 8",
        "it-compliance: 8",
        "mid-market-hr: 8",
    ]


def test_7_joined_in_the_30_days_up_to_2026_11_20() -> None:
    subscribers = read_subscribers(LEADS_PATH).subscribers
    run_date = date.fromisoformat("2026-11-20")
    assert count_joined_since(subscribers, run_date, 30) == 7


def test_joining_exactly_30_days_before_run_date_counts() -> None:
    subscriber = Subscriber(
        first_name="A",
        last_name="B",
        email="a@example.com",
        group="it-compliance",
        joined_on=date.fromisoformat("2026-10-21"),
        consent="form",
    )
    run_date = date.fromisoformat("2026-11-20")
    assert count_joined_since([subscriber], run_date, 30) == 1


def test_run_date_given_as_text_is_turned_into_a_date_first() -> None:
    subscribers = read_subscribers(LEADS_PATH).subscribers
    run_date_text = "2026-11-20"
    run_date = date.fromisoformat(run_date_text)  # check the text once, where it comes in
    assert count_joined_since(subscribers, run_date, 30) == 7  # Claude's case, confirmed by Aimon


def test_next_send_is_first_monday_of_next_month() -> None:
    assert next_send(date.fromisoformat("2026-11-20")) == date.fromisoformat("2026-12-07")


def test_next_send_from_december_rolls_into_next_year() -> None:
    assert next_send(date.fromisoformat("2026-12-07")) == date.fromisoformat("2027-01-04")


def test_get_option_gives_the_word_after_the_option() -> None:
    assert get_option(RUN_ARGS, "--run-date") == "2026-11-20"


def test_get_option_gives_empty_text_when_option_missing() -> None:
    assert get_option(RUN_ARGS, "--since-days") == ""


def test_pick_run_date_uses_run_date_when_given() -> None:
    assert pick_run_date(RUN_ARGS) == date.fromisoformat("2026-11-20")


# check_subject: a list of problems with the Subject line, empty when it is fine.
# Aimon's cases.


def test_empty_subject_is_one_problem_empty() -> None:
    assert check_subject(parse_issue("Subject:\nPreview: Hi").subject) == ["empty"]


def test_subject_of_only_spaces_is_one_problem_empty() -> None:
    assert check_subject(parse_issue("Subject:     \nPreview: Hi").subject) == ["empty"]


def test_no_subject_line_is_one_problem_missing() -> None:
    assert check_subject(parse_issue("Preview: Hi\n\nHi {{first_name}},").subject) == ["missing"]


# Proposed by Claude, answers confirmed by Aimon.


def test_normal_subject_has_no_problems() -> None:
    assert check_subject(parse_issue("Subject: Studio opens Monday\nPreview: Hi").subject) == []


def test_issue_01_subject_has_no_problems() -> None:
    issue = read_issue("issues/issue-01.md")
    assert check_subject(issue.subject) == []


def test_subject_of_exactly_50_characters_is_fine() -> None:
    assert check_subject(parse_issue("Subject: " + "a" * 50 + "\nPreview: Hi").subject) == []


def test_subject_of_51_characters_is_one_problem_too_long() -> None:
    assert check_subject(parse_issue("Subject: " + "a" * 51 + "\nPreview: Hi").subject) == ["too long"]


def test_subject_not_on_the_first_line_is_missing() -> None:
    assert check_subject(parse_issue("Preview: Hi\nSubject: Studio opens Monday").subject) == ["missing"]


def test_empty_file_is_one_problem_missing() -> None:
    assert check_subject(parse_issue("").subject) == ["missing"]


def test_windows_line_ending_does_not_count_toward_length() -> None:
    assert check_subject(parse_issue("Subject: " + "a" * 50 + "\r\nPreview: Hi").subject) == []


# check_issue: every problem with a whole issue, each named for its rule.
# Proposed by Claude, answers confirmed by Aimon.


def test_issue_01_has_no_problems() -> None:
    issue = read_issue("issues/issue-01.md")
    assert check_issue(issue) == []


def test_issue_with_empty_subject_reports_subject_empty() -> None:
    assert check_issue(parse_issue("Subject:\nPreview: Hi\n\nHi {{first_name}},\n\n[Book a seat](https://example.com/book)")) == ["subject empty"]


def test_issue_without_subject_reports_subject_missing() -> None:
    assert check_issue(parse_issue("Preview: Hi\n\nHi {{first_name}},\n\n[Book a seat](https://example.com/book)")) == ["subject missing"]


# check_preview: the preview must not repeat the subject (docs/email-rules.md, rule 2).
# Proposed by Claude, answers confirmed by Aimon.


def test_preview_same_as_subject_is_one_problem_repeats_the_subject() -> None:
    issue = parse_issue("Subject: Studio opens Monday\nPreview: Studio opens Monday")
    assert check_preview(issue.preview, issue.subject) == ["repeats the subject"]


def test_preview_different_from_subject_has_no_problems() -> None:
    issue = parse_issue("Subject: Studio opens Monday\nPreview: Built step by step with Claude Code")
    assert check_preview(issue.preview, issue.subject) == []


def test_no_preview_line_is_not_a_repeat() -> None:
    issue = parse_issue("Subject: Studio opens Monday\n\nHi {{first_name}},")
    assert check_preview(issue.preview, issue.subject) == []


def test_issue_with_repeated_preview_reports_preview_repeats_the_subject() -> None:
    issue = parse_issue("Subject: Studio opens Monday\nPreview: Studio opens Monday\n\nHi {{first_name}},\n\n[Book a seat](https://example.com/book)")
    assert check_issue(issue) == ["preview repeats the subject"]


# check_preview: the preview is 90 characters or fewer (docs/email-rules.md, rule 2).
# Proposed by Claude, answers confirmed by Aimon.


def test_preview_of_exactly_90_characters_is_fine() -> None:
    issue = parse_issue("Subject: Studio opens Monday\nPreview: " + "a" * 90)
    assert check_preview(issue.preview, issue.subject) == []


def test_preview_of_91_characters_is_one_problem_too_long() -> None:
    issue = parse_issue("Subject: Studio opens Monday\nPreview: " + "a" * 91)
    assert check_preview(issue.preview, issue.subject) == ["too long"]


def test_windows_line_ending_does_not_count_toward_preview_length() -> None:
    issue = parse_issue("Subject: Studio opens Monday\r\nPreview: " + "a" * 90 + "\r\n\r\nHi {{first_name}},")
    assert check_preview(issue.preview, issue.subject) == []


def test_issue_01_preview_has_no_problems() -> None:
    issue = read_issue("issues/issue-01.md")
    assert check_preview(issue.preview, issue.subject) == []


def test_issue_with_long_preview_reports_preview_too_long() -> None:
    issue = parse_issue("Subject: Studio opens Monday\nPreview: " + "a" * 91 + "\n\nHi {{first_name}},\n\n[Book a seat](https://example.com/book)")
    assert check_issue(issue) == ["preview too long"]


# check_greeting: the body's first line greets the reader with {{first_name}} (docs/email-rules.md, rule 3).
# Proposed by Claude, answers confirmed by Aimon.


def test_greeting_with_first_name_has_no_problems() -> None:
    issue = parse_issue("Subject: Studio opens Monday\nPreview: Hi\n\nHi {{first_name}},\n\nThe studio opens.")
    assert check_greeting(issue.body) == []


def test_issue_01_greeting_has_no_problems() -> None:
    issue = read_issue("issues/issue-01.md")
    assert check_greeting(issue.body) == []


def test_greeting_without_first_name_is_one_problem_missing() -> None:
    issue = parse_issue("Subject: Studio opens Monday\nPreview: Hi\n\nHi there,\n\nThe studio opens.")
    assert check_greeting(issue.body) == ["missing"]


def test_empty_body_is_one_problem_missing() -> None:
    issue = parse_issue("Subject: Studio opens Monday\nPreview: Hi")
    assert check_greeting(issue.body) == ["missing"]


def test_first_name_only_later_in_the_body_is_missing() -> None:
    issue = parse_issue("Subject: Studio opens Monday\nPreview: Hi\n\nHi there,\n\nSee you soon, {{first_name}}.")
    assert check_greeting(issue.body) == ["missing"]


def test_first_name_with_spaces_inside_the_braces_is_missing() -> None:
    issue = parse_issue("Subject: Studio opens Monday\nPreview: Hi\n\nHi {{ first_name }},")
    assert check_greeting(issue.body) == ["missing"]


def test_issue_without_greeting_reports_greeting_missing() -> None:
    issue = parse_issue("Subject: Studio opens Monday\nPreview: Built step by step\n\nHi there,\n\n[Book a seat](https://example.com/book)")
    assert check_issue(issue) == ["greeting missing"]


# check_main_link: exactly one link written as [Button text](URL) (docs/email-rules.md, rule 4).
# Proposed by Claude, answers confirmed by Aimon.


def test_one_link_has_no_problems() -> None:
    issue = parse_issue("Subject: S\nPreview: P\n\nHi {{first_name}},\n\n[Book a seat](https://example.com/book)")
    assert check_main_link(issue.links) == []


def test_issue_01_main_link_has_no_problems() -> None:
    issue = read_issue("issues/issue-01.md")
    assert check_main_link(issue.links) == []


def test_no_link_is_one_problem_missing() -> None:
    issue = parse_issue("Subject: S\nPreview: P\n\nHi {{first_name}},\n\nThe studio opens Monday.")
    assert check_main_link(issue.links) == ["missing"]


def test_bare_url_without_button_text_is_missing() -> None:
    issue = parse_issue("Subject: S\nPreview: P\n\nHi {{first_name}},\n\nBook at https://example.com/book")
    assert check_main_link(issue.links) == ["missing"]


def test_two_links_is_one_problem_more_than_one() -> None:
    body = "[Book a seat](https://example.com/book)\n[Read more](https://example.com/more)"
    issue = parse_issue("Subject: S\nPreview: P\n\nHi {{first_name}},\n\n" + body)
    assert check_main_link(issue.links) == ["more than one (2 found)"]


def test_issue_with_two_links_reports_main_link_more_than_one() -> None:
    body = "[Book a seat](https://example.com/book)\n[Read more](https://example.com/more)"
    issue = parse_issue("Subject: Studio opens Monday\nPreview: Built step by step\n\nHi {{first_name}},\n\n" + body)
    assert check_issue(issue) == ["main link more than one (2 found)"]


# Issue: a newsletter issue as an object, not raw text.
# Aimon's cases. The link answer was read from issues/issue-01.md by Claude, confirmed by Aimon.


def test_issue_01_has_one_link() -> None:
    issue = read_issue("issues/issue-01.md")
    assert issue.links == ["https://example.com/studio"]


def test_personalize_puts_the_name_and_leaves_unsubscribe_url() -> None:
    issue = read_issue("issues/issue-01.md")
    text = issue.personalize("Fatima")
    assert "Hi Fatima," in text
    assert "{{first_name}}" not in text
    assert "{{unsubscribe_url}}" in text


# import_report: every new sign-up row goes through the Subscriber model.
# (The row-by-row tests for the old file were replaced in Lesson 14.6.)


def signup_report() -> list[str]:
    return import_report(Path(SIGNUPS_PATH).read_text(encoding="utf-8"), RUN_DATE)


def test_blank_rows_are_skipped_not_rejected() -> None:
    assert len(signup_report()) == 8  # Claude's case, confirmed by Aimon


# Lesson 14.5: our own rules, on top of the shape checks.
#   Row 8 in data/new-signups.csv: Daniel Okafor's email is real-looking but not ours
#   (@example.org, not @example.com).
#   Tom Becker joined on 2026-12-03, after the run date 2026-11-30 (a row written here).
FIELD_HEADER = "first_name,last_name,email,group,joined_on,consent\n"


def test_row_8_daniel_email_not_at_example_com_is_rejected() -> None:
    line = signup_report()[7]  # Claude's case, confirmed by Aimon
    assert line.startswith("rejected: Daniel Okafor")
    assert "email" in line


def test_joined_after_run_date_is_rejected() -> None:
    text = FIELD_HEADER + "Tom,Becker,tom.becker@example.com,enterprise-chro,2026-12-03,waitlist form"
    line = import_report(text, RUN_DATE)[0]  # Claude's case, confirmed by Aimon
    assert line.startswith("rejected: Tom Becker")
    assert "joined_on" in line
    assert "after the run date 2026-11-30" in line


def test_joined_on_the_run_date_is_accepted() -> None:
    text = FIELD_HEADER + "Ana,Lee,ana.lee@example.com,it-compliance,2026-11-30,waitlist form"
    assert import_report(text, RUN_DATE) == ["accepted: Ana Lee"]  # Claude's case, confirmed by Aimon


# Lesson 14.6: bad data is a report, not a crash.
# read_subscribers checks the model's rules only (no run date), so Tom is good here.
# One problem = one bad field in one row. Rows are lines in the file; the header is line 1.


def test_new_signups_gives_2_good_subscribers() -> None:
    assert len(read_subscribers(SIGNUPS_PATH).subscribers) == 2


def test_new_signups_gives_6_problems() -> None:
    assert len(read_subscribers(SIGNUPS_PATH).problems) == 6


def test_each_problem_names_its_row_and_field() -> None:
    problems = read_subscribers(SIGNUPS_PATH).problems
    places = [str(problem.row) + " " + problem.field for problem in problems]
    assert places == [  # Claude's case, confirmed by Aimon
        "2 group",
        "3 email",
        "5 joined_on",
        "7 joined_on",
        "8 joined_on",
        "9 email",
    ]


def test_each_problem_names_the_person() -> None:
    problems = read_subscribers(SIGNUPS_PATH).problems
    assert problems[0].name == "Fatima Hassan"  # Claude's case, confirmed by Aimon


def test_clean_file_has_no_problems() -> None:
    assert read_subscribers(LEADS_PATH).problems == []  # Claude's case, confirmed by Aimon


def test_wrong_columns_stop_reading_with_a_plain_sentence() -> None:
    text = "name,email\nAna Lee,ana.lee@example.com"
    try:
        parse_subscribers(text)
        assert False, "wrong columns should stop reading"  # Claude's case, confirmed by Aimon
    except ValueError as error:
        assert "wrong columns" in str(error)


# Lesson 14.6 for import: each rejected row names its line (the header is line 1).


def test_import_rejected_row_names_its_line() -> None:
    line = signup_report()[0]
    assert line.startswith("rejected: Fatima Hassan (line 2) - group")  # Claude's case, confirmed by Aimon


def test_import_line_numbers_follow_the_file() -> None:
    line = signup_report()[7]
    assert line.startswith("rejected: Daniel Okafor (line 9) - email")  # Claude's case, confirmed by Aimon


def test_import_new_signups_rejects_7_rows() -> None:
    rejected = [line for line in signup_report() if line.startswith("rejected")]
    assert len(rejected) == 7  # Claude's case, confirmed by Aimon: only Nadia is accepted (Tom joins after the run date)


def test_import_wrong_columns_stop_with_a_plain_sentence() -> None:
    text = "name,email\nAna Lee,ana.lee@example.com"
    try:
        import_report(text, RUN_DATE)
        assert False, "wrong columns should stop the import"  # Claude's case, confirmed by Aimon
    except ValueError as error:
        assert "wrong columns" in str(error)


# A bad --run-date is the user's mistake: one plain sentence, no traceback.


def test_bad_run_date_gives_a_plain_sentence() -> None:
    args = ["mailroom", "import", "data/new-signups.csv", "--run-date", "20-11-2026"]
    try:
        pick_run_date(args)
        assert False, "a bad run date should stop the run"
    except ValueError as error:
        assert str(error) == (
            "The run date 20-11-2026 is not a real date. Write it as YYYY-MM-DD, for example 2026-11-20."
        )


# send --dry-run: check the issue first, then one plan entry per subscriber.

SEND_RUN_DATE = date(2026, 12, 7)


def test_dry_run_plan_has_24_entries() -> None:
    issue = read_issue("issues/issue-01.md")
    subscribers = read_subscribers(LEADS_PATH).subscribers
    assert len(build_plan(issue, subscribers)) == 24


def test_first_entry_goes_to_ayesha_with_hi_ayesha() -> None:
    issue = read_issue("issues/issue-01.md")
    subscribers = read_subscribers(LEADS_PATH).subscribers
    first = build_plan(issue, subscribers)[0]
    assert first["to"] == "ayesha.khan@example.com"
    assert "Hi Ayesha" in first["text"]


def test_every_placeholder_is_filled() -> None:
    issue = read_issue("issues/issue-01.md")
    subscribers = read_subscribers(LEADS_PATH).subscribers
    text = build_plan(issue, subscribers)[0]["text"]
    assert "{{" not in text
    assert "12 Leaf Lane, Portland, OR 97201" in text
    assert "https://laxisource-mailroom.example/unsubscribe" in text


def test_issue_that_fails_the_check_writes_no_plan() -> None:
    issue = parse_issue("Preview: no subject line\n\nHi {{first_name}},\n\n[Book a seat](https://example.com/book)")
    subscribers = read_subscribers(LEADS_PATH).subscribers
    path = "outbox/failed-check-plan.json"
    problems = write_dry_run(issue, subscribers, SEND_RUN_DATE, path)
    assert problems == ["subject missing"]
    try:
        Path(path).read_text(encoding="utf-8")
        written = True
    except FileNotFoundError:
        written = False
    assert not written


# send: one JSON body per email, sent to the practice server (spec: notes/send-spec.md).


def first_plan_entry() -> dict[str, str]:
    issue = read_issue("issues/issue-01.md")
    subscribers = read_subscribers(LEADS_PATH).subscribers
    return build_plan(issue, subscribers)[0]


def test_payload_goes_to_the_practice_address() -> None:
    assert email_payload(first_plan_entry())["to"] == ["delivered@resend.dev"]


def test_payload_keeps_the_subject() -> None:
    assert email_payload(first_plan_entry())["subject"] == "The Lexisource HR Studio opens Monday"


def test_payload_text_starts_with_hi_ayesha() -> None:
    text = str(email_payload(first_plan_entry())["text"])
    assert text.startswith("Hi Ayesha,")


def test_payload_is_from_mailroom() -> None:
    assert email_payload(first_plan_entry())["from"] == "mailroom@resend.dev"


def test_refused_note_names_line_email_status_and_message() -> None:
    entry = {"to": "priya.raman@example.com", "subject": "Hello", "text": "Hi Priya,"}
    note = send_note(3, entry, 422, "Missing required field: to")
    assert note == "line 3  priya.raman@example.com  422: Missing required field: to"


def test_a_busy_server_503_is_retried() -> None:
    assert should_retry(503) is True


def test_a_422_is_never_retried() -> None:
    assert should_retry(422) is False


def test_a_404_is_never_retried() -> None:
    assert should_retry(404) is False


def test_a_429_is_retried() -> None:
    assert should_retry(429) is True  # Aimon's new rule (2026-12-02): a 429 can succeed later


def test_a_422_shows_the_servers_message() -> None:
    assert refused_reason(422, "Missing required field: subject") == "Missing required field: subject"


def test_a_404_says_the_id_is_unknown() -> None:
    reason = refused_reason(404, "Email not found")
    assert reason == "the server does not know that email id"  # Claude's case, confirmed by Aimon


def test_no_connection_says_the_server_is_not_running_and_how_to_start_it() -> None:
    assert no_server_message("http://localhost:4000") == (
        "The practice server is not running at http://localhost:4000. "
        "Start it with: npx emulate start --service resend"
    )  # Claude's case, confirmed by Aimon (Aimon chose to name the real URL)


def test_no_connection_names_the_url_that_was_tried() -> None:
    assert "http://localhost:4999" in no_server_message("http://localhost:4999")  # Claude's case, confirmed by Aimon


def test_no_api_url_uses_the_practice_server() -> None:
    assert api_base(None) == "http://localhost:4000"  # Claude's case, confirmed by Aimon


def test_an_empty_api_url_uses_the_practice_server() -> None:
    assert api_base("") == "http://localhost:4000"  # Claude's case, confirmed by Aimon


def test_the_api_url_from_the_environment_is_used() -> None:
    assert api_base("http://localhost:4999") == "http://localhost:4999"  # Claude's case, confirmed by Aimon


def test_emails_are_posted_to_the_emails_endpoint() -> None:
    assert emails_url("http://localhost:4999") == "http://localhost:4999/emails"  # Claude's case, confirmed by Aimon


# Retry only what can succeed later: no connection, a timeout, a 429 or a 5xx. At most 3 tries, growing waits.


def test_a_500_is_retried() -> None:
    assert should_retry(500) is True  # Claude's case, confirmed by Aimon


def test_a_502_is_retried() -> None:
    assert should_retry(502) is True  # Claude's case, confirmed by Aimon


def test_a_400_is_never_retried() -> None:
    assert should_retry(400) is False  # Claude's case, confirmed by Aimon


def test_a_409_is_never_retried() -> None:
    assert should_retry(409) is False  # Claude's case, confirmed by Aimon


def test_a_200_is_not_retried() -> None:
    assert should_retry(200) is False  # Claude's case, confirmed by Aimon


def test_at_most_3_tries() -> None:
    assert len(RETRY_WAITS) + 1 == 3  # one wait before each try after the first


def test_each_wait_is_longer_than_the_last() -> None:
    assert RETRY_WAITS[0] > 0
    assert RETRY_WAITS[1] > RETRY_WAITS[0]


def test_no_server_still_raises_after_the_retries() -> None:
    payload = email_payload(first_plan_entry())
    try:
        post_email("http://localhost:4001", payload, "issue-01/test@example.com", [0.0, 0.0])
        raised = False
    except httpx.ConnectError:
        raised = True
    assert raised  # Claude's case, confirmed by Aimon: nothing listens on 4001; no waiting in the test


def test_no_answer_in_time_says_what_and_what_next() -> None:
    assert timeout_message("http://localhost:4000") == (
        "The server at http://localhost:4000 did not answer within 5 seconds, 3 times. "
        "Check that it is running and try again."
    )  # Claude's case, confirmed by Aimon


# Every send has an idempotency key, made from the issue and the recipient.


def test_issue_name_is_the_file_name_without_folder_or_md() -> None:
    assert issue_name("issues/issue-01.md") == "issue-01"  # Claude's case, confirmed by Aimon


def test_idempotency_key_joins_issue_and_recipient() -> None:
    assert idempotency_key("issue-01", "ayesha@example.com") == "issue-01/ayesha@example.com"  # Claude's case, confirmed by Aimon


def test_same_issue_and_recipient_give_the_same_key() -> None:
    assert idempotency_key("issue-01", "ayesha@example.com") == idempotency_key("issue-01", "ayesha@example.com")


def test_another_recipient_gives_another_key() -> None:
    assert idempotency_key("issue-01", "ayesha@example.com") != idempotency_key("issue-01", "ben@example.com")


def test_another_issue_gives_another_key() -> None:
    assert idempotency_key("issue-01", "ayesha@example.com") != idempotency_key("issue-02", "ayesha@example.com")


def test_send_headers_carry_the_idempotency_key() -> None:
    assert send_headers("issue-01/ayesha@example.com") == {"Idempotency-Key": "issue-01/ayesha@example.com"}


# report: after a send, how many emails each group got, and any failures (from outbox/sent.json).


def test_after_a_send_to_all_24_each_group_got_8_and_no_failures() -> None:
    subscribers = read_subscribers(LEADS_PATH).subscribers
    sent = [SentEmail(id="email-" + s.email, to=s.email, status=200) for s in subscribers]
    assert send_report(sent, subscribers) == [
        "enterprise-chro: 8",
        "it-compliance: 8",
        "mid-market-hr: 8",
        "No failures.",
    ]  # Aimon's case (8 per group, no failures); wording confirmed by Aimon


def test_a_failed_email_is_listed_in_the_report() -> None:
    subscribers = read_subscribers(LEADS_PATH).subscribers
    sent = [SentEmail(id="", to="ayesha.khan@example.com", status=422)]
    assert send_report(sent, subscribers)[-1] == "failed: ayesha.khan@example.com (status 422)"  # Claude's case, confirmed by Aimon


def test_read_sent_turns_sent_json_text_into_sent_emails() -> None:
    text = '{"emails": [{"id": "abc", "to": "ayesha.khan@example.com", "status": 200}]}'
    assert read_sent(text) == [SentEmail(id="abc", to="ayesha.khan@example.com", status=200)]  # Claude's case, confirmed by Aimon


def test_read_sent_refuses_an_entry_without_a_status() -> None:
    text = '{"emails": [{"id": "abc", "to": "ayesha.khan@example.com"}]}'
    try:
        read_sent(text)
        refused = False
    except ValueError:
        refused = True
    assert refused  # Claude's case, confirmed by Aimon


# mailroom guard: reads a Claude Code hook's tool call (JSON text) and checks every to, cc and bcc.
def test_guard_blocks_a_real_address_with_a_reason() -> None:
    text = '{"tool_name": "send-email", "tool_input": {"to": ["sara.ali@gmail.com"], "subject": "Hi"}}'
    # Claude's case: the exact wording of the reason
    assert guard_reasons(text) == [
        "to: sara.ali@gmail.com is not a practice address. Only @example.com and @resend.dev may get email."
    ]


def test_guard_lets_a_practice_address_through() -> None:
    text = '{"tool_name": "send-email", "tool_input": {"to": ["delivered@resend.dev"], "subject": "Hi"}}'
    assert guard_reasons(text) == []


def test_guard_lets_another_tool_through() -> None:
    text = '{"tool_name": "Bash", "tool_input": {"command": "ls"}}'
    assert guard_reasons(text) == []


def test_subscribers_path_gives_the_subscribers_option() -> None:
    # Claude's case
    assert subscribers_path(["mailroom", "report", "--subscribers", "data/new.csv"]) == "data/new.csv"


def test_subscribers_path_defaults_to_the_main_file() -> None:
    # Claude's case
    assert subscribers_path(["mailroom", "report"]) == "data/subscribers.csv"


# mailroom check-hook: after Claude writes or edits a file, find the issue file it saved (if any).
def test_saved_issue_path_gives_a_written_issue_file() -> None:
    # Claude's case
    text = '{"tool_name": "Write", "tool_input": {"file_path": "/home/me/mailroom/issues/issue-02.md", "content": "x"}}'
    assert saved_issue_path(text) == "/home/me/mailroom/issues/issue-02.md"


def test_saved_issue_path_gives_an_edited_issue_file() -> None:
    # Claude's case
    text = '{"tool_name": "Edit", "tool_input": {"file_path": "issues/issue-01.md", "old_string": "a", "new_string": "b"}}'
    assert saved_issue_path(text) == "issues/issue-01.md"


def test_saved_issue_path_skips_a_file_outside_issues() -> None:
    # Claude's case
    text = '{"tool_name": "Write", "tool_input": {"file_path": "/home/me/mailroom/docs/email-rules.md", "content": "x"}}'
    assert saved_issue_path(text) is None


def test_saved_issue_path_skips_a_file_in_issues_that_is_not_markdown() -> None:
    # Claude's case
    text = '{"tool_name": "Write", "tool_input": {"file_path": "issues/notes.txt", "content": "x"}}'
    assert saved_issue_path(text) is None


def test_saved_issue_path_skips_a_tool_without_a_file() -> None:
    # Claude's case
    text = '{"tool_name": "Bash", "tool_input": {"command": "ls"}}'
    assert saved_issue_path(text) is None


def test_saved_issue_path_refuses_text_that_is_not_json() -> None:
    # Claude's case
    refused = False
    try:
        saved_issue_path("not json")
    except ValueError:
        refused = True
    assert refused


def test_saved_issue_path_gives_an_email_in_a_campaign_emails_folder() -> None:
    # Claude's case: the studio keeps emails in campaigns/<name>/emails/
    text = '{"tool_name": "Write", "tool_input": {"file_path": "/home/me/mailroom/campaigns/test/emails/welcome.md", "content": "x"}}'
    assert saved_issue_path(text) == "/home/me/mailroom/campaigns/test/emails/welcome.md"


def test_saved_issue_path_skips_a_campaign_file_outside_emails() -> None:
    # Claude's case
    text = '{"tool_name": "Write", "tool_input": {"file_path": "campaigns/test/brief.md", "content": "x"}}'
    assert saved_issue_path(text) is None
