# issue.py: check a whole newsletter issue against every rule, using the checks in checks.py

from mailroom.checks import check_subject


def check_issue(issue_text: str) -> list[str]:
    """Promise: give back every problem with the issue, in the order of docs/email-rules.md; [] means fine."""
    # Only rule 1 has a check so far. Add the next rule's problems here as its check is written.
    subject_problems: list[str] = ["subject " + problem for problem in check_subject(issue_text)]
    return subject_problems
