SUBJECT_LIMIT = 50  # docs/email-rules.md, rule 1
PREVIEW_LIMIT = 90  # docs/email-rules.md, rule 2


def check_subject(subject: str | None) -> list[str]:
    """Promise: the problems with an issue's subject (None means no Subject: line), [] if it is fine."""
    if subject is None:
        return ["missing"]
    if subject == "":
        return ["empty"]
    if len(subject) > SUBJECT_LIMIT:
        return ["too long"]
    return []


def check_preview(preview: str | None, subject: str | None) -> list[str]:
    """Promise: the problems with an issue's preview, [] if it is fine.
    It needs the subject too, because rule 2 says the preview must not repeat it."""
    problems: list[str] = []
    if preview is None:
        return problems
    if len(preview) > PREVIEW_LIMIT:
        problems.append("too long")
    if preview == subject:
        problems.append("repeats the subject")
    return problems


def check_greeting(body: str) -> list[str]:
    """Promise: ["missing"] unless the body's first line greets the reader with {{first_name}}, else []."""
    first_line = body.split("\n")[0]
    # Splitting on the placeholder gives 2 or more pieces only when it is in the line.
    if len(first_line.split("{{first_name}}")) < 2:
        return ["missing"]
    return []


def check_main_link(links: list[str]) -> list[str]:
    """Promise: the problems with the issue's links (from Issue.links), [] when there is exactly one."""
    if len(links) == 0:
        return ["missing"]
    if len(links) > 1:
        return ["more than one (" + str(len(links)) + " found)"]
    return []
