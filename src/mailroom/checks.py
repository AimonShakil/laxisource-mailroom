SUBJECT_LIMIT = 50  # docs/email-rules.md, rule 1


def check_subject(subject: str | None) -> list[str]:
    """Promise: the problems with an issue's subject (None means no Subject: line), [] if it is fine."""
    if subject is None:
        return ["missing"]
    if subject == "":
        return ["empty"]
    if len(subject) > SUBJECT_LIMIT:
        return ["too long"]
    return []
