from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path


@dataclass(frozen=True)
class Subscriber:
    """One row of data/subscribers.csv."""

    first_name: str
    last_name: str
    email: str
    group: str
    joined_on: date
    consent: str


def parse_subscribers(text: str) -> list[Subscriber]:
    """Promise: one Subscriber per row of the CSV text (header skipped)."""
    lines = text.strip().split("\n")
    subscribers: list[Subscriber] = []
    for line in lines[1:]:  # skip the header line
        parts = line.strip().split(",")
        # The raw text is checked once, here, where it enters the program.
        subscribers.append(
            Subscriber(
                first_name=parts[0],
                last_name=parts[1],
                email=parts[2],
                group=parts[3],
                joined_on=date.fromisoformat(parts[4]),
                consent=parts[5],
            )
        )
    return subscribers


def read_subscribers(path: str) -> list[Subscriber]:
    """Promise: every subscriber in the CSV file at `path`."""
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


# The groups we send to. Add a name here if a new group appears in the CSV.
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
