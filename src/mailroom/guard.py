import json

from pydantic import BaseModel

# Our recipient rule: @example.com for test data, @resend.dev for practice sends.
ALLOWED_DOMAINS: list[str] = ["example.com", "resend.dev"]


class HookCall(BaseModel):
    """The tool call a Claude Code hook gets on standard input (only the fields we use)."""

    tool_name: str
    tool_input: dict[str, object]


class EmailInput(BaseModel):
    """One email's recipients: lists of addresses, empty when missing.
    A single address not in a list is refused, so the call is blocked, never let through."""

    to: list[str] = []
    cc: list[str] = []
    bcc: list[str] = []


class BatchInput(BaseModel):
    """send-batch-emails sends a list of emails."""

    emails: list[EmailInput]


def is_allowed_recipient(address: str) -> bool:
    """Promise: True only for name@example.com or name@resend.dev."""
    parts = address.split("@")
    return len(parts) == 2 and parts[1] in ALLOWED_DOMAINS


def tool_short_name(tool_name: str) -> str:
    """Promise: the last piece of an MCP tool name ("mcp__resend__send-email" gives "send-email")."""
    parts = tool_name.split("__")
    return parts[len(parts) - 1]


def address_reasons(field: str, addresses: list[str]) -> list[str]:
    """Promise: one reason per address in this field that fails the recipient rule."""
    return [
        field + ": " + address + " is not a practice address. Only @example.com and @resend.dev may get email."
        for address in addresses
        if not is_allowed_recipient(address)
    ]


def email_reasons(email: EmailInput) -> list[str]:
    """Promise: every reason from the to, cc and bcc of one email."""
    return address_reasons("to", email.to) + address_reasons("cc", email.cc) + address_reasons("bcc", email.bcc)


def guard_reasons(text: str) -> list[str]:
    """Promise: every reason to block this tool call; [] means let it through.
    Raises ValueError when the text is not a tool call we can read."""
    call = HookCall.model_validate(json.loads(text))
    # An MCP tool arrives as mcp__<server>__send-email, so only the last piece is compared.
    name = tool_short_name(call.tool_name)
    reasons: list[str] = []
    if name == "send-email":
        reasons = email_reasons(EmailInput.model_validate(call.tool_input))
    elif name == "send-batch-emails":
        for email in BatchInput.model_validate(call.tool_input).emails:
            for reason in email_reasons(email):
                reasons.append(reason)
    return reasons
