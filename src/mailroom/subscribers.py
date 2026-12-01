from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

# The only groups a subscriber may be in. Add a name here if a new group appears.
Group = Literal["enterprise-chro", "it-compliance", "mid-market-hr"]

# The header line every subscriber file must start with.
HEADER = "first_name,last_name,email,group,joined_on,consent"
FIELDS: list[str] = ["first_name", "last_name", "email", "group", "joined_on", "consent"]


class Subscriber(BaseModel):
    """One subscriber. The fields are the rules every row must follow."""

    first_name: str
    last_name: str
    # Our rule: only our practice addresses, name@example.com. A real-looking
    # address at any other domain (like @example.org) is refused.
    email: str = Field(pattern=r"^[a-z0-9.]+@example\.com$")
    group: Group
    joined_on: date
    consent: str  # "not empty" comes with Lesson 14.5


def row_to_dict(line: str) -> dict[str, str]:
    """Promise: one CSV line as {field name: raw text}, nothing checked yet."""
    parts = line.strip().split(",")
    row: dict[str, str] = {}
    i = 0
    while i < len(FIELDS) and i < len(parts):
        row[FIELDS[i]] = parts[i]
        i += 1
    return row


def is_blank_row(line: str) -> bool:
    """Promise: True when every field on the line is empty (like ",,,,,")."""
    for part in line.strip().split(","):
        if part != "":
            return False
    return True


@dataclass(frozen=True)
class Problem:
    """One bad field in one row: where it is, whose it is, and what is wrong."""

    row: int  # the line in the file; the header is line 1
    name: str
    field: str
    message: str


@dataclass(frozen=True)
class ReadResult:
    """What reading a file gives: the good subscribers and every problem found."""

    subscribers: list[Subscriber]
    problems: list[Problem]


def check_header(line: str) -> None:
    """Promise: nothing when the header line has our columns; ValueError when not."""
    if line.strip().split(",") != FIELDS:
        raise ValueError("The file has the wrong columns. The first line must be: " + HEADER)


def parse_subscribers(text: str) -> ReadResult:
    """Promise: every good row as a Subscriber, and every bad field as a Problem.

    Wrong columns stop reading at once (ValueError): no row can be read then.
    """
    lines = text.strip().split("\n")
    check_header(lines[0])
    subscribers: list[Subscriber] = []
    problems: list[Problem] = []
    row_number = 1  # the header
    for line in lines[1:]:
        row_number += 1
        if not is_blank_row(line):
            row = row_to_dict(line)
            name = row.get("first_name", "") + " " + row.get("last_name", "")
            # The raw text goes through the model once, here, where it enters the program.
            try:
                subscribers.append(Subscriber.model_validate(row))
            except ValidationError as error:
                # Collect, do not stop at the first: one Problem per bad field.
                for problem in error.errors():
                    field = str(problem["loc"][0])
                    problems.append(Problem(row_number, name, field, problem["msg"]))
    return ReadResult(subscribers, problems)


def joined_after(subscriber: Subscriber, run_date: date) -> bool:
    """Promise: True when the subscriber joined after run_date (a date in the future)."""
    return subscriber.joined_on > run_date


def import_report(text: str, run_date: date) -> list[str]:
    """Promise: one line per non-blank row, "accepted: ..." or "rejected: ... (line N) - reason".

    Wrong columns stop the import at once (ValueError).
    """
    lines = text.strip().split("\n")
    check_header(lines[0])
    report: list[str] = []
    row_number = 1  # the header
    for line in lines[1:]:
        row_number += 1
        if not is_blank_row(line):
            row = row_to_dict(line)
            name = row.get("first_name", "") + " " + row.get("last_name", "")
            where = name + " (line " + str(row_number) + ")"
            try:
                subscriber = Subscriber.model_validate(row)
                # The model sees one row at a time; the run date is not in the row,
                # so this rule is our own code, after the model.
                if joined_after(subscriber, run_date):
                    reason = " - joined_on: after the run date " + run_date.isoformat()
                    report.append("rejected: " + where + reason)
                else:
                    report.append("accepted: " + name)
            except ValidationError as error:
                reasons = ""
                separator = " - "  # before the first reason; "; " between the others
                for problem in error.errors():
                    field = str(problem["loc"][0])
                    reasons += separator + field + ": " + problem["msg"]
                    separator = "; "
                report.append("rejected: " + where + reasons)
    return report


def read_subscribers(path: str) -> ReadResult:
    """Promise: the good subscribers and every problem in the CSV file at `path`."""
    return parse_subscribers(Path(path).read_text(encoding="utf-8"))


def count_emails(subscribers: list[Subscriber]) -> int:
    """Promise: how many subscribers there are (one email each)."""
    return len(subscribers)


def count_group(subscribers: list[Subscriber], group: str) -> int:
    """Promise: count the subscribers whose group equals `group`."""
    count = 0
    for subscriber in subscribers:
        if subscriber.group == group:
            count += 1
    return count


def list_subscribers(subscribers: list[Subscriber]) -> list[str]:
    """Promise: one line per subscriber, as "First Last <email>"."""
    return [s.first_name + " " + s.last_name + " <" + s.email + ">" for s in subscribers]


# The groups we send to, in the order the summary shows them (same names as Group).
GROUPS: list[str] = ["enterprise-chro", "it-compliance", "mid-market-hr"]


def subscriber_summary(subscribers: list[Subscriber]) -> list[str]:
    """Promise: the total line first, then one "group: count" line per group."""
    summary: list[str] = ["Total subscribers: " + str(count_emails(subscribers))]
    for group in GROUPS:
        summary.append(group + ": " + str(count_group(subscribers, group)))
    return summary


def count_joined_since(subscribers: list[Subscriber], run_date: date, days: int) -> int:
    """Promise: count subscribers whose joined_on is in the `days` days up to run_date."""
    cutoff = run_date - timedelta(days=days)
    count = 0
    for subscriber in subscribers:
        if subscriber.joined_on >= cutoff and subscriber.joined_on <= run_date:
            count += 1
    return count
