import sys
from datetime import date
from pathlib import Path

from mailroom.dates import next_send
from mailroom.subscribers import (
    ReadResult,
    count_joined_since,
    import_report,
    read_subscribers,
    subscriber_summary,
)

SUBSCRIBERS_PATH = "data/subscribers.csv"


def get_option(args: list[str], name: str) -> str:
    """Promise: the word after `name` in args, or "" if `name` is not there."""
    i = 0
    while i < len(args) - 1:
        if args[i] == name:
            return args[i + 1]
        i += 1
    return ""


def pick_run_date(args: list[str]) -> date:
    """Promise: the --run-date from args, or today if none was given."""
    text = get_option(args, "--run-date")
    if text:
        return date.fromisoformat(text)
    # The only place that reads today's date: the logic always gets it passed in.
    return date.today()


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


def main() -> None:
    """Runs for `uv run mailroom ...` (see [project.scripts] in pyproject.toml)."""
    # sys.argv is the list of words typed after `uv run`: [".../mailroom", "subscribers"]
    command = ""
    if len(sys.argv) > 1:
        command = sys.argv[1]
    if command == "subscribers":
        path = get_option(sys.argv, "--file") or SUBSCRIBERS_PATH
        result = load_subscribers(path)
        if result is None:
            sys.exit(2)  # the whole file cannot be used
        if result.problems:
            show_problems(result, path)
            sys.exit(1)  # some rows are bad
        subscribers = result.subscribers
        for line in subscriber_summary(subscribers):
            print(line)
        since_days = get_option(sys.argv, "--since-days")
        if since_days:
            run_date = pick_run_date(sys.argv)
            count = count_joined_since(subscribers, run_date, int(since_days))
            print("Joined in the last " + since_days + " days: " + str(count))
    elif command == "next-send":
        run_date = pick_run_date(sys.argv)
        print("Next send: " + str(next_send(run_date)))
    elif command == "import" and len(sys.argv) > 2:
        # A file we did not write: every row goes through the Subscriber model.
        path = sys.argv[2]
        run_date = pick_run_date(sys.argv)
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
    else:
        print("Usage: uv run mailroom subscribers [--file F] [--since-days N] [--run-date YYYY-MM-DD]")
        print("       uv run mailroom next-send [--run-date YYYY-MM-DD]")
        print("       uv run mailroom import <file> [--run-date YYYY-MM-DD]")
