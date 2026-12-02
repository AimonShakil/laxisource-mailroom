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


def check_preview(preview: str | None, subject: str | None) -> list[str]:
    """Promise: the problems with an issue's preview, [] if it is fine.
    It needs the subject too, because rule 2 says the preview must not repeat it."""
    if preview is not None and preview == subject:
        return ["repeats the subject"]
    return []
