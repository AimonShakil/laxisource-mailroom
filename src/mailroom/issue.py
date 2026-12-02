# issue.py: a newsletter issue as an object, and check_issue to test it against every rule

from pathlib import Path

from mailroom.checks import (
    check_greeting,
    check_main_link,
    check_preview,
    check_subject,
)


def _after_label(line: str, label: str) -> str | None:
    """Promise: the text after `label` if the line starts with it, else None."""
    # Splitting on the label leaves "" in front only when the line starts with it.
    parts = line.strip().split(label)
    if len(parts) < 2 or parts[0] != "":
        return None
    return parts[1].strip()


def _find_links(body: str) -> list[str]:
    """Promise: every URL written as [Button text](URL) in the body, in order."""
    links: list[str] = []
    # Each piece after "](" starts with a URL that ends at the next ")".
    for piece in body.split("](")[1:]:
        links.append(piece.split(")")[0])
    return links


class Issue:
    """One newsletter issue: its subject, preview, body, and the links in the body."""

    def __init__(self, subject: str | None, preview: str | None, body: str) -> None:
        self.subject = subject  # None when there is no Subject: line
        self.preview = preview  # None when there is no Preview: line
        self.body = body
        self.links = _find_links(body)

    def personalize(self, first_name: str) -> str:
        """Promise: the body with first_name where {{first_name}} was; other {{...}} stay as they are."""
        parts = self.body.split("{{first_name}}")
        text = parts[0]
        for part in parts[1:]:
            text = text + first_name + part
        return text


def parse_issue(text: str) -> Issue:
    """Promise: an Issue built from the raw text of an issue file."""
    lines = text.strip().split("\n")
    i = 0
    subject = _after_label(lines[i], "Subject:")
    if subject is not None:
        i += 1
    preview = None
    if i < len(lines):
        preview = _after_label(lines[i], "Preview:")
        if preview is not None:
            i += 1
    body = ""
    for line in lines[i:]:
        body = body + line.strip() + "\n"
    return Issue(subject, preview, body.strip())


def read_issue(path: str) -> Issue:
    """Promise: the issue file at `path`, as an Issue."""
    return parse_issue(Path(path).read_text(encoding="utf-8"))


def check_issue(issue: Issue) -> list[str]:
    """Promise: give back every problem with the issue, in the order of docs/email-rules.md; [] means fine."""
    # Rules 1 to 4 so far. Add the next rule's problems here.
    subject_problems: list[str] = ["subject " + problem for problem in check_subject(issue.subject)]
    preview_problems: list[str] = ["preview " + problem for problem in check_preview(issue.preview, issue.subject)]
    greeting_problems: list[str] = ["greeting " + problem for problem in check_greeting(issue.body)]
    link_problems: list[str] = ["main link " + problem for problem in check_main_link(issue.links)]
    return subject_problems + preview_problems + greeting_problems + link_problems
