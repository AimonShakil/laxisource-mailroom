import os
import sys
from datetime import date
from pathlib import Path

import httpx

from mailroom.dates import next_send
from mailroom.guard import guard_reasons
from mailroom.issue import Issue, check_issue, read_issue
from mailroom.report import read_sent, send_report
from mailroom.savecheck import saved_issue_path
from mailroom.send import (
    api_base,
    build_plan,
    issue_name,
    no_server_message,
    send_all,
    sent_json,
    timeout_message,
    write_dry_run,
)
from mailroom.subscribers import (
    ReadResult,
    Subscriber,
    count_joined_since,
    import_report,
    read_subscribers,
    subscriber_summary,
)

SUBSCRIBERS_PATH = "data/subscribers.csv"
PLAN_PATH = "outbox/plan.json"
SENT_PATH = "outbox/sent.json"


def get_option(args: list[str], name: str) -> str:
    """Promise: the word after `name` in args, or "" if `name` is not there."""
    i = 0
    while i < len(args) - 1:
        if args[i] == name:
            return args[i + 1]
        i += 1
    return ""


def subscribers_path(args: list[str]) -> str:
    """Promise: the file after --subscribers in args, or the main subscriber file."""
    return get_option(args, "--subscribers") or SUBSCRIBERS_PATH


def pick_run_date(args: list[str]) -> date:
    """Promise: the --run-date from args, or today if none was given."""
    text = get_option(args, "--run-date")
    if text:
        try:
            return date.fromisoformat(text)
        except ValueError:
            raise ValueError(
                "The run date " + text + " is not a real date. Write it as YYYY-MM-DD, for example 2026-11-20."
            )
    # The only place that reads today's date: the logic always gets it passed in.
    return date.today()


def run_date_or_stop(args: list[str]) -> date:
    """Promise: the run date; a bad --run-date prints one sentence and exits with 2."""
    try:
        return pick_run_date(args)
    except ValueError as error:
        print(error)
        sys.exit(2)  # no row can be checked without a real run date


def load_subscribers(path: str) -> ReadResult | None:
    """Promise: the file read and checked, or None after one plain sentence
    when the whole file cannot be used (no file, wrong columns)."""
    try:
        return read_subscribers(path)
    except FileNotFoundError:
        print("No file at " + path + ". Check the name and run again.")
    except ValueError as error:
        print(str(error) + " (in " + path + ")")
    return None


def show_problems(result: ReadResult, path: str) -> None:
    """Prints every problem with its row and field, then the count."""
    for problem in result.problems:
        print("line " + str(problem.row) + "  " + problem.name + "  " + problem.field + ": " + problem.message)
    good = str(len(result.subscribers))
    print(good + " good, " + str(len(result.problems)) + " problems in " + path)
    print("Fix these rows and run again.")


def send_issue(issue_path: str, issue: Issue, subscribers: list[Subscriber], run_date: date) -> None:
    """Checks the issue, sends one email per subscriber to the practice server, prints every refused email."""
    problems = check_issue(issue)
    if problems:
        for problem in problems:
            print(issue_path + ": " + problem)
        print("Fix the issue and run again. No email was sent.")
        sys.exit(1)  # the issue fails a rule
    plan = build_plan(issue, subscribers)
    base = api_base(os.environ.get("RESEND_API_URL"))  # the environment is outside the program, so only commands reads it
    try:
        result = send_all(plan, base, issue_name(issue_path))
    except httpx.ConnectError:
        print(no_server_message(base))
        sys.exit(2)  # nothing can be sent
    except httpx.TimeoutException:
        print(timeout_message(base))
        sys.exit(2)  # nothing more can be sent
    notes = result.notes
    try:
        Path(SENT_PATH).write_text(sent_json(result.sent), encoding="utf-8")
    except FileNotFoundError:
        print("No outbox/ folder to write " + SENT_PATH + " in. Make it with: mkdir outbox")
    for note in notes:
        print(note)
    sent = str(len(plan) - len(notes))
    print("Sent " + sent + " of " + str(len(plan)) + " emails to " + base + " (run date " + run_date.isoformat() + ").")
    if notes:
        sys.exit(1)  # some emails were refused


def check_only(issue_path: str) -> None:
    """Checks the issue against docs/email-rules.md and prints every problem; sends nothing."""
    try:
        issue = read_issue(issue_path)
    except FileNotFoundError:
        print("No issue at " + issue_path + ". Check the name and run again.")
        sys.exit(2)  # nothing to check
    problems = check_issue(issue)
    for problem in problems:
        print(issue_path + ": " + problem)
    if problems:
        print(str(len(problems)) + " problems. Fix the issue and run again.")
        sys.exit(1)  # the issue fails a rule
    print(issue_path + ": no problems")


def run_guard() -> None:
    """Reads a Claude Code hook's tool call from standard input. Exit 2 blocks the call, exit 0 lets it through."""
    text = sys.stdin.read()
    try:
        reasons = guard_reasons(text)
    except ValueError as error:
        # A call we cannot read is blocked, never let through.
        print("mailroom guard could not read the tool call, so it is blocked: " + str(error), file=sys.stderr)
        sys.exit(2)
    for reason in reasons:
        print(reason, file=sys.stderr)
    if reasons:
        sys.exit(2)  # the hook blocks the tool call and shows Claude these reasons


def run_check_hook() -> None:
    """Reads a Claude Code PostToolUse hook's tool call from standard input. When Claude has just
    saved an issue file, checks it: exit 2 shows Claude every problem, exit 0 means nothing to report."""
    text = sys.stdin.read()
    try:
        issue_path = saved_issue_path(text)
    except ValueError as error:
        print("mailroom check-hook could not read the tool call: " + str(error), file=sys.stderr)
        sys.exit(2)
    if issue_path is None:
        return  # not an issue file, nothing to check
    try:
        issue = read_issue(issue_path)
    except FileNotFoundError:
        print("mailroom check-hook found no issue at " + issue_path + " to check.", file=sys.stderr)
        sys.exit(2)
    problems = check_issue(issue)
    for problem in problems:
        print(issue_path + ": " + problem, file=sys.stderr)
    if problems:
        # The hook shows Claude these lines: the rules are not Claude's to bend, so it asks.
        print("This issue breaks docs/email-rules.md. Stop and ask the user what to do; do not change it on your own.", file=sys.stderr)
        sys.exit(2)


def show_report(path: str) -> None:
    """Prints how many emails each group got in the last send, then every failure."""
    try:
        sent = read_sent(Path(SENT_PATH).read_text(encoding="utf-8"))
    except FileNotFoundError:
        print("No " + SENT_PATH + " yet. Send an issue first: uv run mailroom send issues/issue-01.md")
        sys.exit(2)  # nothing to report on
    except ValueError as error:
        print(SENT_PATH + " is not in the shape send writes: " + str(error))
        sys.exit(2)  # the whole file cannot be used
    result = load_subscribers(path)
    if result is None:
        sys.exit(2)  # the whole file cannot be used
    for line in send_report(sent, result.subscribers):
        print(line)
    if len([e for e in sent if e.status != 200]) > 0:
        sys.exit(1)  # some emails failed


def main() -> None:
    """Runs for `uv run mailroom ...` (see [project.scripts] in pyproject.toml)."""
    # sys.argv is the list of words typed after `uv run`: [".../mailroom", "subscribers"]
    command = ""
    if len(sys.argv) > 1:
        command = sys.argv[1]
    if command == "subscribers":
        path = get_option(sys.argv, "--file") or subscribers_path(sys.argv)
        since_days = get_option(sys.argv, "--since-days")
        # Check the run date at the edge, before anything is printed.
        run_date = run_date_or_stop(sys.argv)
        result = load_subscribers(path)
        if result is None:
            sys.exit(2)  # the whole file cannot be used
        if result.problems:
            show_problems(result, path)
            sys.exit(1)  # some rows are bad
        subscribers = result.subscribers
        for line in subscriber_summary(subscribers):
            print(line)
        if since_days:
            count = count_joined_since(subscribers, run_date, int(since_days))
            print("Joined in the last " + since_days + " days: " + str(count))
    elif command == "next-send":
        run_date = run_date_or_stop(sys.argv)
        print("Next send: " + str(next_send(run_date)))
    elif command == "import" and len(sys.argv) > 2:
        # A file we did not write: every row goes through the Subscriber model.
        path = sys.argv[2]
        run_date = run_date_or_stop(sys.argv)
        try:
            report = import_report(Path(path).read_text(encoding="utf-8"), run_date)
        except FileNotFoundError:
            print("No file at " + path + ". Check the name and run again.")
            sys.exit(2)  # the whole file cannot be used
        except ValueError as error:
            print(str(error) + " (in " + path + ")")
            sys.exit(2)  # the whole file cannot be used
        rejected = 0
        for line in report:
            print(line)
            if line.startswith("rejected"):
                rejected += 1
        if rejected > 0:
            sys.exit(1)  # some rows are bad
    elif command == "send" and len(sys.argv) > 2:
        issue_path = sys.argv[2]
        run_date = run_date_or_stop(sys.argv)
        try:
            issue = read_issue(issue_path)
        except FileNotFoundError:
            print("No issue at " + issue_path + ". Check the name and run again.")
            sys.exit(2)
        path = subscribers_path(sys.argv)
        result = load_subscribers(path)
        if result is None:
            sys.exit(2)  # the whole file cannot be used
        if result.problems:
            show_problems(result, path)
            sys.exit(1)  # some rows are bad
        if "--dry-run" not in sys.argv:
            send_issue(issue_path, issue, result.subscribers, run_date)
            return
        try:
            problems = write_dry_run(issue, result.subscribers, run_date, PLAN_PATH)
        except FileNotFoundError:
            print("No outbox/ folder to write the plan in. Make it with: mkdir outbox")
            sys.exit(2)
        if problems:
            for problem in problems:
                print(issue_path + ": " + problem)
            print("Fix the issue and run again. No plan was written.")
            sys.exit(1)  # the issue fails a rule
        count = str(len(result.subscribers))
        print("Dry run: " + count + " emails planned in " + PLAN_PATH + " (run date " + run_date.isoformat() + "). Nothing was sent.")
    elif command == "check" and len(sys.argv) > 2:
        check_only(sys.argv[2])
    elif command == "report":
        show_report(subscribers_path(sys.argv))
    elif command == "guard":
        run_guard()
    elif command == "check-hook":
        run_check_hook()
    else:
        print("Usage: uv run mailroom subscribers [--subscribers F] [--since-days N] [--run-date YYYY-MM-DD]")
        print("       uv run mailroom next-send [--run-date YYYY-MM-DD]")
        print("       uv run mailroom import <file> [--run-date YYYY-MM-DD]")
        print("       uv run mailroom send <issue> [--dry-run] [--run-date YYYY-MM-DD] [--subscribers F]")
        print("       uv run mailroom check <issue>")
        print("       uv run mailroom report [--subscribers F]")
        print("       uv run mailroom guard  (reads a Claude Code hook's tool call from standard input)")
        print("       uv run mailroom check-hook  (checks the issue file a Claude Code hook says was saved)")
