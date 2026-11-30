from datetime import date, timedelta
from pathlib import Path


def read_leads(path: str) -> str:
    """Promise: give back the whole file as one piece of text."""
    return Path(path).read_text(encoding="utf-8")


def count_emails(text: str) -> int:
    """Promise: count the lead rows (one email per row, header not counted)."""
    lines = text.strip().split("\n")
    return len(lines) - 1  # minus 1 for the header line


def count_group(text: str, group: str) -> int:
    """Promise: count the rows whose group column equals `group`."""
    lines = text.strip().split("\n")
    count = 0
    for line in lines[1:]:  # skip the header line
        parts = line.strip().split(",")
        if parts[3] == group:
            count += 1
    return count


def list_subscribers(text: str) -> list[str]:
    """Promise: one line per lead, as "First Last <email>" (header skipped)."""
    lines = text.strip().split("\n")
    subscribers: list[str] = []
    for line in lines[1:]:  # skip the header line
        parts = line.strip().split(",")
        subscribers.append(parts[0] + " " + parts[1] + " <" + parts[2] + ">")
    return subscribers


# The groups we send to. Add a name here if a new group appears in the CSV.
GROUPS: list[str] = ["enterprise-chro", "it-compliance", "mid-market-hr"]


def subscriber_summary(text: str) -> list[str]:
    """Promise: the total line first, then one "group: count" line per group."""
    summary: list[str] = ["Total subscribers: " + str(count_emails(text))]
    for group in GROUPS:
        summary.append(group + ": " + str(count_group(text, group)))
    return summary


def count_joined_since(text: str, run_date: date, days: int) -> int:
    """Promise: count rows whose joined_on is in the `days` days up to run_date."""
    cutoff = run_date - timedelta(days=days)
    lines = text.strip().split("\n")
    count = 0
    for line in lines[1:]:  # skip the header line
        parts = line.strip().split(",")
        joined_on = date.fromisoformat(parts[4])
        if joined_on >= cutoff and joined_on <= run_date:
            count += 1
    return count
