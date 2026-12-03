# savecheck.py: for the PostToolUse hook, find the issue file Claude just saved (if any)

import json

from pydantic import BaseModel

from mailroom.guard import HookCall

# Folders whose .md files are emails: issues/, and campaigns/<name>/emails/ in the studio.
EMAIL_FOLDERS: list[str] = ["issues", "emails"]


class SavedFile(BaseModel):
    """The part of a Write or Edit call we use: the file it saved. "" when the tool saves no file."""

    file_path: str = ""


def saved_issue_path(text: str) -> str | None:
    """Promise: the path of the .md file in an issues/ or emails/ folder this tool call saved, or None.
    Raises ValueError when the text is not a tool call we can read."""
    call = HookCall.model_validate(json.loads(text))
    path = SavedFile.model_validate(call.tool_input).file_path
    parts = path.split("/")
    if len(parts) < 2:
        return None
    folder = parts[len(parts) - 2]
    name = parts[len(parts) - 1]
    # Splitting on "." leaves "md" as the last piece only for a Markdown file.
    pieces = name.split(".")
    if folder in EMAIL_FOLDERS and len(pieces) > 1 and pieces[len(pieces) - 1] == "md":
        return path
    return None
