from datetime import date
from pathlib import Path

from mailroom.checks import check_subject
from mailroom.commands import get_option, pick_run_date
from mailroom.dates import next_send
from mailroom.issue import check_issue, parse_issue, read_issue
from mailroom.subscribers import (
    Subscriber,
    count_emails,
    count_group,
    count_joined_since,
    import_report,
    list_subscribers,
    read_subscribers,
    subscriber_summary,
)

LEADS_PATH = "data/subscribers.csv"
SIGNUPS_PATH = "data/new-signups.csv"
RUN_DATE = date(2026, 11, 30)
RUN_ARGS = ["mailroom.py", "next-send", "--run-date", "2026-11-20"]


def test_reading_the_file_gives_subscriber_records() -> None:
    subscribers = read_subscribers(LEADS_PATH)
    assert type(subscribers[0]) is Subscriber  # Claude's case, confirmed by Aimon


def test_there_are_24_emails() -> None:
    subscribers = read_subscribers(LEADS_PATH)
    assert count_emails(subscribers) == 24


def test_it_compliance_group_has_8_rows() -> None:
    subscribers = read_subscribers(LEADS_PATH)
    assert count_group(subscribers, "it-compliance") == 8


def test_list_subscribers_gives_one_line_per_lead() -> None:
    subscribers = read_subscribers(LEADS_PATH)
    assert len(list_subscribers(subscribers)) == 24


def test_list_subscribers_skips_the_header() -> None:
    subscribers = read_subscribers(LEADS_PATH)
    assert list_subscribers(subscribers)[0] == "Ayesha Khan <ayesha.khan@example.com>"


def test_summary_shows_total_then_count_per_group() -> None:
    subscribers = read_subscribers(LEADS_PATH)
    assert subscriber_summary(subscribers) == [
        "Total subscribers: 24",
        "enterprise-chro: 8",
        "it-compliance: 8",
        "mid-market-hr: 8",
    ]


def test_7_joined_in_the_30_days_up_to_2026_11_20() -> None:
    subscribers = read_subscribers(LEADS_PATH)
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
    subscribers = read_subscribers(LEADS_PATH)
    run_date_text = "2026-11-20"
    run_date = date.fromisoformat(run_date_text)  # check the text once, where it comes in
    assert count_joined_since(subscribers, run_date, 30) == 7  # Claude's case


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
    assert check_issue(parse_issue("Subject:\nPreview: Hi")) == ["subject empty"]


def test_issue_without_subject_reports_subject_missing() -> None:
    assert check_issue(parse_issue("Preview: Hi\n\nHi {{first_name}},")) == ["subject missing"]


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
# Aimon's predictions (notes/predictions.md): all 8 rejected, date format is wrong.


def signup_report() -> list[str]:
    return import_report(Path(SIGNUPS_PATH).read_text(encoding="utf-8"), RUN_DATE)


def test_new_signups_accepts_no_rows() -> None:
    report = signup_report()
    accepted = [line for line in report if line.startswith("accepted")]
    assert len(accepted) == 0


def test_row_1_fatima_is_rejected_for_date_and_group() -> None:
    line = signup_report()[0]
    assert line.startswith("rejected: Fatima Hassan")
    assert "joined_on" in line
    assert "group" in line


def test_row_2_sofia_is_rejected_for_date() -> None:
    line = signup_report()[1]
    assert line.startswith("rejected: Sofia Martins")
    assert "joined_on" in line


def test_row_3_nadia_is_rejected_for_date() -> None:
    line = signup_report()[2]
    assert line.startswith("rejected: Nadia Petrova")
    assert "joined_on" in line


def test_row_4_amara_is_rejected_for_date() -> None:
    line = signup_report()[3]
    assert line.startswith("rejected: Amara Diallo")
    assert "joined_on" in line


def test_row_5_tom_is_rejected_for_date() -> None:
    line = signup_report()[4]
    assert line.startswith("rejected: Tom Becker")
    assert "joined_on" in line


def test_row_6_priya_is_rejected_for_date() -> None:
    line = signup_report()[5]
    assert line.startswith("rejected: Priya Raman")
    assert "joined_on" in line


def test_row_7_ravi_is_rejected_for_date() -> None:
    line = signup_report()[6]
    assert line.startswith("rejected: Ravi Menon")
    assert "joined_on" in line


def test_row_8_daniel_is_rejected_for_date() -> None:
    line = signup_report()[7]
    assert line.startswith("rejected: Daniel Okafor")
    assert "joined_on" in line


def test_blank_rows_are_skipped_not_rejected() -> None:
    assert len(signup_report()) == 8  # Claude's case


# Lesson 14.5: our own rules, on top of the shape checks.
# data/new-signups-fixed.csv has every row in our format, so the shape checks pass.
# Two rows are still wrong for us:
#   Leila Haddad's email is real-looking but not ours (@example.org, not @example.com)
#   Tom Becker joined on 2026-12-03, after the run date 2026-11-30
FIXED_SIGNUPS_PATH = "data/new-signups-fixed.csv"
FIELD_HEADER = "first_name,last_name,email,group,joined_on,consent\n"


def fixed_report() -> list[str]:
    return import_report(Path(FIXED_SIGNUPS_PATH).read_text(encoding="utf-8"), RUN_DATE)


def test_email_not_at_example_com_is_rejected() -> None:
    line = fixed_report()[2]  # Claude's case
    assert line.startswith("rejected: Leila Haddad")
    assert "email" in line


def test_joined_after_run_date_is_rejected() -> None:
    line = fixed_report()[3]  # Claude's case
    assert line.startswith("rejected: Tom Becker")
    assert "joined_on" in line
    assert "after the run date 2026-11-30" in line


def test_joined_on_the_run_date_is_accepted() -> None:
    text = FIELD_HEADER + "Ana,Lee,ana.lee@example.com,it-compliance,2026-11-30,waitlist form"
    assert import_report(text, RUN_DATE) == ["accepted: Ana Lee"]  # Claude's case


def test_fixed_signups_accepts_the_other_three() -> None:
    accepted = [line for line in fixed_report() if line.startswith("accepted")]
    assert accepted == [  # Claude's case
        "accepted: Fatima Hassan",
        "accepted: Nadia Petrova",
        "accepted: Daniel Okafor",
    ]

