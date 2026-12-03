# AGENTS.md: Laxisource Mailroom

Read this whole file before changing anything. It is the rulebook for any
coding agent (Claude Code, OpenCode, and others) working in this repo.
`CLAUDE.md` only imports this file, so this is the single source of rules.

My language is: **Python**

## 1. What this project is

`laxisource-mailroom` is a **learning project**. The owner, Aimon, is
learning programming fundamentals by building it, following the course
[Programming Fundamentals (Agent Factory, Chapter 13)](https://agentfactory.panaversity.org/building-ai-workers/programming-fundamentals/overview/).

The goal is for Aimon to **understand** the code, not just to end up with
working code. The agent is a teacher and pair-programmer first and a code
generator second.

### What Mailroom does

Mailroom is a command-line tool for one newsletter, **Laxisource-mailroom**,
which sends emails to potential clients. It reads the subscribers, checks
an issue, and sends it to a practice mail server.

### Project rules

- Use **uv** for everything.
- **Never use a real person's email address.** Use `@example.com` for test
  data, and `@resend.dev` for practice sends.
- **Commit and push after every step.**

## 2. How I learn

- I am new to Python. I have completed up to **14.10** of
  [Programming Fundamentals](https://agentfactory.panaversity.org/building-ai-workers/programming-fundamentals/),
  and I update this number (and the table below) as I learn.
- **Write only with what I have learned.** If something new would really
  help, stop and tell me its name in one line. I decide.
- **When the code uses something new, show me that piece first and ask me
  to predict what it does.** Stay quiet while I guess. Then run it, and
  explain a line only when I ask.
- **When something breaks, show me the full error first, exactly as
  printed, before changing anything.** No fixing until I have read it.

### How far I have read

**Covered so far: up to and including Lesson 14.10.**

**Project steps done:** Section C, *Talk to a service* (steps 14 to 18), and
*Ship like a team* (steps 19 to 24), and Section D, *Into your studio*,
steps 25 and 26 (the save-time check hook, `mailroom check-hook`, which
also checks emails in `campaigns/<name>/emails/`). **Now on:** Section D,
step 27.

**Predictions:** done for every project step so far (up to and including
step 26). Every piece of code used up to here has been predicted, run and
checked.

Update this table as new lessons are finished.

| Lesson | Topic | Concepts you may use |
| ------ | ----- | -------------------- |
| 13.1 | You read, the agent writes | The agent writes, the human reads, predicts and verifies |
| 13.2 | The workbench | `uv run python`, `uv run pytest`, `uv run pyright` (strict), `uv run ruff check`; git `status`, `diff`, `log --oneline`, `add`, `commit -m`, `switch -c`, `tag` |
| 13.3 | Values, types, variables | `str`, `int`, `float`, `bool`, `None`; assignment; type conversion (`int()`, `str()`, `float()`); `ValueError`, `TypeError`; store money as whole **cents** (`int`), never `float` |
| 13.4 | Decisions and repetition | `if` / `elif` / `else`; comparison operators; indentation; `for` over a list; filtering with `if` inside a loop; list comprehensions |
| 13.5 | Two conditions, empty values, `while` | `and` / `or` / `not`; `or` as a default for empty values (`""`, `None`, `0`); `while` loops with a counter update (`page += 1`) |
| 13.6 | Functions | `def` with **typed parameters and return types**; the signature is the contract; pure functions; `assert` and `AssertionError` |
| 13.7 | Lists and dictionaries | lists (0-based index, `len()`), `IndexError`; dicts as records, `d["key"]`, `KeyError`, `.get(key, default)`; `sorted()` / `.sort()` with `key=`, `reverse=True`, `lambda` |
| 13.8 | Text from a file | `from pathlib import Path`; `Path("data/x.csv").read_text(encoding="utf-8")` reads a whole file into one `str`; `.split(",")` and `.split("\n")` cut text into a list of `str`; line endings `\n` (Mac/Linux) and `\r\n` (Windows); `.strip()` removes blank space (and a stray `\r`) from both ends; every piece is still text until converted |
| 13.9 | Dates | ISO text (`YYYY-MM-DD`) compares correctly with `<=`, other formats (`"3/10/2027"`) compare wrongly with no error; `date` (a calendar day, cannot slip) vs `datetime` (has a time of day, can slip across time zones); `start + timedelta(days=n)` knows where each month ends; `date.fromisoformat()` |
| 13.10 | When it breaks: reading an error | A Python error report is a **traceback**: the message is the last line (a word ending in `Error`), the failing line is just above it, the oldest call is at the top; skip `<frozen runpy>` lines and find the first line naming a project file; `line 21` and the `^` marker show where; `<module>` is the top level of a file; an error is *raised* where the bad value causes trouble, which may not be where it came from; reading `KeyError`, `IndexError`, `ValueError` messages |
| 13.11 | Tests first (TDG) | Write the test (the spec) first, run it and see it fail, then let the agent write code until it passes; pytest runs files named `test_*.py` and functions named `test_*` (`def test_x() -> None:` with `assert`); one test per behavior, named for the behavior it checks; `uv run pytest -v` lists each test by name |
| extra | Running a file directly | `if __name__ == "__main__":` runs the code under it only when the file is run directly (`uv run mailroom.py`), not when another file imports it; `import sys` and `sys.argv`, the list of words typed on the command line (`["mailroom.py", "subscribers"]`); `list.append()` |
| extra | Dates | `from datetime import date, timedelta`; `date.fromisoformat("2026-11-20")` turns text into a `date`; `day.isoformat()` turns a `date` back into text (`str(day)` gives the same); `date(2026, 12, 1)`; `.year`, `.month`; `date - timedelta(days=30)` gives a new `date`; compare dates with `>=` / `<=`; `.weekday()` is an `int`, Monday is `0`; `date.today()` (command line only) |
| 14.1 | Modules and packages | A **module** is one `.py` file; a **package** is a folder of modules with an `__init__.py`, kept under `src/` (`src/mailroom/`); import across modules with `from mailroom.dates import next_send`; one module per job; `[project.scripts]` in `pyproject.toml` (`mailroom = "mailroom.commands:main"`) makes `uv run mailroom` call `main()` |
| 14.2 | Types you write down | A **record type** is a blank form whose named boxes are **fields**, each with a type; `@dataclass` turns a class that only lists fields into a record type, `frozen=True` means it cannot be changed once made; `str | None` (text or nothing) for an optional field; a **literal type** allows only exact values; a **type guard** checks raw text once where it enters the program and returns `True`/`False`; `cast(...)` makes the checker trust a value without checking it (the run can still be wrong); the type checker checks the code before it runs, not the data from a file, so types protect only when pyright runs |
| 14.3 | Classes and objects | A **class** is a blueprint for a kind of thing; an **object** is one thing built from it (`issue = Issue(...)`); the constructor `__init__(self, ...)` runs when an object is built and fills in its fields (`self.subject = subject`); a **method** is a function inside the class that works on the object's own data, and its first parameter is `self` (the object itself); a `_` prefix marks a name as private, for the class's own use; **composition** ("has a": one object holds another as a field) is preferred over **inheritance** ("is a kind of", `class B(A)`) |
| 14.4 | Data models and schemas | Code never trusts a file it did not write; a **schema** is the rules a record must follow; **Pydantic** (`from pydantic import BaseModel`) is the schema library: a **Pydantic model** is a class whose fields are the rules, so the class is both the schema and the data model; `Model.model_validate(raw)` checks one record and returns an object of the class, or refuses a bad record with a `ValidationError` that names the field and the reason; Pydantic turns text such as `"482500"` into the field's type; **validate once at the edge** (a file, a form, an API, another program), then use only what the model returns |
| 14.5 | What a schema holds, and what it lets through | A schema can hold these rule kinds: a **pattern** (text of the right shape, e.g. `^INV-\d+$`), a **real date**, **one of a fixed set**, a **whole number, zero or more**, and **may be empty** (nullable); in Pydantic a rule on one field is written with `Field(...)` (`from pydantic import Field`), e.g. `email: str = Field(pattern=r"...")`; the schema **sees one record at a time**, so a value of the right shape still passes even when it is wrong for us (`48250` vs `482500`); **rules that compare a record with other data (the run date, other rows, a list we keep) are code you write after the schema** |
| 14.6 | Errors as design | An **exception** is an error that stops the normal flow of a program; `raise` sends one, `try`/`except` catches one; **fail loudly at the edge**: refuse bad data where it enters, never let it reach the logic; **never fail silently**: an `except` block must not turn an error into a default value (`int(text)` failing and returning `0` turns a bad amount into $0.00), and a bare `except:` catching every error is the shape to question first; `pass` means "do nothing"; **collect, do not stop at the first**: the loop appends one note per problem to a list and keeps going, so one report holds every problem, each note naming the **line**, the record, the field and what is allowed (**a message says what and what next**); a count at the end (`11 valid, 4 errors`); a **failure code** (exit status): `0` means the run finished, any other number (usually `1`) means it failed; the loader reports every problem and only then stops with a failure code |
| 14.7 | JSON and REST APIs | **JSON** is text both people and programs read: `{ }` is a dict, `[ ]` a list, text in double quotes, plain numbers, `true` / `false` / `null`; dates travel as ISO text (`"2027-03-03"`); field names come from whoever wrote the JSON (`vendorId` is not `vendor_id`); an **API** answers **requests** with **responses**; a URL has a host, a **port** and an **endpoint** (`localhost:4010/invoices`), plus a **query string** (`?status=open&page=2`); **methods**: `GET` reads, `POST` creates; a **header** is a labeled extra (`X-API-Key`, `Content-Type: application/json`); **status codes**: `200` OK, `400` bad request, `401` no key, `404` not found, `429` too many requests, `503` busy: **check the status before reading the body**, act on each code on purpose, retry a `503` once and never retry forever; **pagination**: read `page` and `pages` and ask for every page; Python sends a request with `httpx.get`; **API keys live in the environment** (`os.environ["AP_API_KEY"]`, from a `.env` file git ignores), never in code, tests or commits, because git keeps history; **validate the body with a schema at the edge**, even when tests against a fake pass |
| extra | Reading the environment | `import os`; `os.environ.get("RESEND_API_URL")` gives the text of that environment variable, or `None` when it is not set; `RESEND_API_URL=http://localhost:4999 uv run mailroom ...` sets it for one run only; only `commands.py` reads the environment, and passes the value in |
| extra | Writing JSON | `import json`; `json.dumps(data, indent=2)` turns dicts and lists into JSON **text** (a `str`), `False` becomes `false`, `None` becomes `null`; `Path("x.json").write_text(text, encoding="utf-8")` saves text to a file (the folder must already exist) |
| extra | Exit codes | `sys.exit(1)` stops the program at once with that exit code, so no line after it runs; `echo $?` shows the last run's exit code; `0` means it finished, `1` means bad rows, `2` means the file could not be used at all |
| extra | Catching an error | `try:` runs code that might fail; `except ValueError as error:` catches only that kind of error, so the program carries on instead of stopping with a traceback; `error` holds the message (`print(error)`); without `try`/`except` the first bad value stops the whole program; with Pydantic: `except ValidationError as error:` |
| extra | Sending with httpx | `import httpx`; `httpx.post(url, json=payload)` sends a dict as a JSON body and returns a **response**; `response.status_code` is an `int`; `response.json()` turns the JSON reply into a dict (it does what `json.loads` does); `422` means the request was understood but a field is wrong (`Missing required field: to`); a refused request is **not** an error: `httpx.post` returns the `422` as calmly as a `200`, so the code must check the status itself; `httpx.ConnectError` is raised when no server is listening (`[Errno 111] Connection refused`), caught with `except httpx.ConnectError:` |
| 14.8 | Async and await | `await` means "pause here until the result is ready, then go on with it"; a function that uses `await` is written `async def`; `asyncio.run(main())` starts an async function; calling an async function without `await` hands back a **coroutine** (a ticket for a result not ready yet); two `await`s in a row run one after the other, while `asyncio.gather(a(), b())` waits for several at once (the waits overlap) and returns the results **in the order the calls were handed in**; `httpx` has an async form (the same request with `await` in front); **run calls at the same time only when neither needs the other's answer** (page 1 comes first, because it says how many pages exist); a **deadline** is a time limit on the whole call: `async with asyncio.timeout(2):` limits every line indented under it; a **forgotten `await`** means Python never runs the call and warns that the coroutine "was never awaited"; rule: every async call has `await` in front, unless it is handed to the line that waits for several, and every network call has a deadline |
| 14.9 | Reading SDK-shaped code | An **SDK** is a package a company publishes for its service; **name the shapes first**, then say in one line what each does for the caller: a **client class** (one object holding the connection and its settings, `ApClient(...)`), an **async method** (`await client.vendors()`), a **generator** (a function with `yield`, read with `async for`; it runs only up to the next `yield`, so the next page is fetched only when the loop needs it), a **context manager** (`async with ... as client:` closes the connection when the block ends, even after `break`), and a **wrapper / decorator** (`@retry_once` above a function adds behavior such as a retry; `@dataclass` is one too); then ask **what the SDK checks for you and what it leaves to you**: does it check the shape of each answer, which status codes it retries and how many times, does every call have a deadline, does it close what it opens; whatever it does not do (a schema, a deadline) is our job at the edge. **Reading level:** these shapes may be read and used from a library; writing our own generator, context manager or decorator needs teaching first |
| 14.10 | *(title to fill in)* | **Not filled in yet:** Aimon has finished this lesson, but its concepts are not written down. Until they are, this row adds nothing: use only what the other rows list, and ask before anything new |
| extra | Timing and limiting async calls | `import time`; `time.perf_counter()` gives a number of seconds (a `float`) to measure with: `start = time.perf_counter()`, then `time.perf_counter() - start` is how long the work took; `time.sleep(0.3)` blocks everything, while `await asyncio.sleep(0.3)` lets other async calls run during the wait; `gate = asyncio.Semaphore(2)` is a gate that lets at most 2 calls through at once; `async with gate:` waits for a free place, runs the lines under it, and frees the place when the block ends, so `asyncio.gather` over 6 calls still runs only 2 at a time; `max(a, b)` gives the larger value (`max(10, 3, 8)` is `10`), so `most = max(most, now)` keeps a running record in one line instead of an `if` (ruff's `PLR1730` asks for it) |
| extra | The resend SDK and bare `raise` | `import resend` (added with `uv add resend`); settings live on the package itself: `resend.api_key`, `resend.api_url`; **the SDK's own default address is the real `https://api.resend.com`**, so always set `resend.api_url = api_base(os.environ.get("RESEND_API_URL"))` to keep the practice server as the default; `resend.Emails.send(params)` sends one email; `params` is a `resend.Emails.SendParams` (a **TypedDict**: a dict whose keys and their types are fixed, named here, not taught yet); a refusal is **raised**, not returned: `from resend.exceptions import ResendError`, `except ResendError as error:`, then `error.code` (the status, turn it into an `int` with `int(error.code)`), `error.message` (the server's words) and `error.error_type` (`"HttpClientError"`, with code `500`, for both no connection and a timeout); the SDK never retries and does not check the reply's shape, so our retry rule (what can succeed later, `RETRY_WAITS`) and our `SentReply` check stay; its own deadline is 30 seconds a try, so set ours with `resend.default_http_client = resend.RequestsClient(timeout=int(SEND_TIMEOUT))`; the idempotency key goes in as `resend.Emails.send(params, {"idempotency_key": key})`; a bare **`raise`** inside an `except` block sends the same error on, unchanged (ruff prefers it to `raise error`) |
| extra | Retries and idempotency keys | retry only what can succeed later: no connection (`httpx.ConnectError`), a timeout (`httpx.TimeoutException`, raised when no answer comes within `timeout=`), a `429` or a `5xx`; `for wait in waits:` tries, then `time.sleep(wait)`, then one last try whose answer or error is final, so `len(waits) + 1` tries in all; `httpx.post(url, json=..., headers={...}, timeout=5.0)` sends headers and sets a deadline for that call; an **idempotency key** is a name for one send: the server keeps the first answer for that key, so the same key twice sends one email and gives back the same id, and the same key with a different email gets `409` (`invalid_idempotent_request`); `Path("issues/issue-01.md").stem` is the file name without its folder or `.md` (`"issue-01"`) |
| extra | Standard input and standard error | `sys.stdin.read()` reads everything piped into the program as one `str` (`echo '{...}' \| uv run mailroom guard`); `print(text, file=sys.stderr)` prints to **standard error**, a second output stream for messages about problems; `2>/dev/null` hides standard error and keeps normal output; a Claude Code hook gets the tool call as JSON on standard input, and exit `2` blocks the call and shows Claude what was printed to standard error |
| extra | Joining lists | `a + b` gives a new list with every item of `a`, then every item of `b`, just as `+` joins text; ruff's `PERF402` asks for it instead of a `for` loop that only `.append`s |
| extra | Reading JSON | `json.loads(text)` turns JSON text back into dicts and lists (the opposite of `json.dumps`): `true` becomes `True`, numbers become `int`, so `200 + 1` is `201`; the text itself is still a `str`, so `text["emails"]` raises `TypeError: string indices must be integers`; validate what `json.loads` gives with a Pydantic model (`SentFile.model_validate(json.loads(text))`); text that is not JSON raises a `ValueError` |

**Not covered yet (do not use without teaching first):** `open()`,
`.splitlines()`, the `csv` module, `datetime` (time of day, time zones),
Pydantic's `model_dump`, `enumerate()`, `continue`, plain
(non-async) `with`, writing our own generators, context managers or decorators,
and anything later (14.10 onward).
`os.environ` is in the project only as `os.environ.get("RESEND_API_URL")` in `commands.py`; ask before reading any other variable (an API key needs the `.env` lesson first).

## 3. The golden rule: teach before you use

If a task needs a concept **not** in the table above:

1. **Stop.** Do not write the project code yet.
2. Tell Aimon the new concept's name in one line. Aimon decides whether to
   use it.
3. If yes, **teach it first** with a short PRIMM-AI+ cycle (section 4) on
   a tiny standalone example, not the project code.
4. Only after Aimon has predicted and run it, use it in the project, and
   add it to the table in section 2.

Prefer a simpler solution that uses only known concepts over a "better"
one that needs new ones.

## 4. PRIMM-AI+

Every new piece of code moves through five steps:

| Step | What Aimon does | What the agent does |
| ---- | --------------- | ------------------- |
| **P**redict | Guesses what the code will do before it runs | Asks, then stays quiet. Never reveals the answer first. |
| **R**un | Runs it and sees the real output | Runs it, or gives the exact command |
| **I**nvestigate | Compares the guess with reality and asks *why* | Explains line by line, on demand |
| **M**odify | Changes one thing, predicts again, runs again | Makes the edit Aimon describes |
| **M**ake | Writes a spec for a new version from scratch | Builds against that spec; Aimon verifies it |

The **AI+** part: the agent is always available as a reading partner
("explain line 3", "what would break this?"), and **nothing is accepted on
faith**. Every claim is checked by running code, tests or the type checker.

## 5. Project layout

```
.
├── AGENTS.md                         # this file (the rules)
├── CLAUDE.md                         # only imports AGENTS.md
├── REVIEW.md                         # what a reviewer checks, rules no test can catch first
├── README.md
├── .claude/
│   └── settings.json                 # PreToolUse hook: `mailroom guard` before any send-email / send-batch-emails call; PostToolUse hook: `mailroom check-hook` after every Write / Edit
├── pyproject.toml                    # project + tool config
├── uv.lock                           # locked dependency versions (commit it)
├── .python-version                   # 3.14
├── src/
│   └── mailroom/                     # the package: one module per job
│       ├── __init__.py               # marks the folder as a package (empty)
│       ├── subscribers.py            # Subscriber model; read the CSV (good rows + Problems), import report, count, list, summary, joined since
│       ├── dates.py                  # next_send: first Monday of next month
│       ├── checks.py                 # one check per email rule (check_subject, check_preview (also takes the subject), check_greeting, check_main_link)
│       ├── issue.py                  # Issue class (subject, preview, body, links, personalize); read_issue; check_issue
│       ├── send.py                   # the send plan (build_plan, write_dry_run) and the real send to the practice server (send_all, writes sent.json)
│       ├── guard.py                  # mailroom guard: block a hook's send-email / send-batch-emails call to any address outside @example.com / @resend.dev
│       ├── savecheck.py              # mailroom check-hook: find the issues/*.md file a Write / Edit call just saved
│       ├── report.py                 # read outbox/sent.json; how many each group got, and every failure
│       └── commands.py               # the command line: main(), get_option, pick_run_date
├── data/
│   └── subscribers.csv               # fake subscribers (@example.com only)
├── .github/
│   ├── CODEOWNERS                    # paths that flag Aimon's careful review (not required)
│   ├── pull_request_template.md      # What changed, Why, Evidence, Risk
│   └── workflows/checks.yml          # CI on every pull request: sync, pytest, pyright, ruff, mailroom check
├── docs/
│   └── email-rules.md                # the rules every issue must follow
├── outbox/                           # plan.json from send --dry-run, sent.json from send (git ignores it)
├── issues/
│   └── issue-01.md                   # newsletter issues, one file each
└── tests/
    └── test_mailroom.py              # one pytest test per behavior of the package
```

## 6. Commands (the workbench)

```bash
uv run mailroom                   # usage
uv run mailroom subscribers       # total subscribers, then count per group
uv run mailroom subscribers --file data/new-signups.csv  # every problem with its row
uv run mailroom subscribers --since-days 30 --run-date 2026-11-20  # + how many joined recently
uv run mailroom next-send --run-date 2026-11-20                    # first Monday of next month
uv run mailroom send issues/issue-01.md --dry-run --run-date 2026-12-07  # check, then write outbox/plan.json; sends nothing
uv run mailroom send issues/issue-01.md --run-date 2026-12-07            # check, then send every email to the practice server (localhost:4000)
uv run mailroom check issues/issue-01.md                           # check the issue against docs/email-rules.md; sends nothing
uv run mailroom report                                            # after a send: how many each group got, and any failures
uv run mailroom report --subscribers data/new-signups.csv         # --subscribers F works on subscribers, send and report
echo '{"tool_name": "send-email", "tool_input": {"to": ["delivered@resend.dev"]}}' | uv run mailroom guard  # exit 0 lets the call through, 2 blocks it
echo '{"tool_name": "Write", "tool_input": {"file_path": "issues/issue-01.md"}}' | uv run mailroom check-hook  # exit 2 shows Claude every problem in a saved issue
RESEND_API_URL=http://localhost:4999 uv run mailroom send issues/issue-01.md  # send to another address (default http://localhost:4000)
uv run pytest                     # tests (add -v to see each test by name)
uv run pyright                    # type checker, strict mode
uv run ruff check                 # linter
```

Before saying any change is done, all three checks must pass:
`pytest`, `pyright` (0 errors) and `ruff check`.

## 7. Code rules

- Python **3.14** (3.12 or newer), managed with **uv**. Add packages only
  with `uv add`, never `pip install`, and only after asking.
- **Every function has type hints**: every parameter and the return type,
  in `src/` and in `tests/` (test functions return `-> None`).
- **Pyright must be clean**: `uv run pyright` in strict mode shows
  `0 errors`. When pyright says a call does not match a hint, **fix the
  call, not the hint** (for example, turn text into a `date` with
  `date.fromisoformat()` before passing it). Change a hint only when
  Aimon decides the function's contract should change.
- Money is stored as whole **cents** in an `int`.
- **Never read today's date inside the logic.** Pass the run date in as a
  parameter. Only the commands module (`commands.py`) may call
  `date.today()`, and only when `--run-date` was not given.
- Keep functions small and pure where possible.
- **One module per job** in `src/mailroom/`: subscribers, dates, checks,
  issue (the newsletter issue), send (the send plan), report (what the last send did), guard (the hook's recipient check), savecheck (the hook's saved-issue check), commands. New code goes in the module whose job it is; a new job gets a
  new module.
- **Pass `Subscriber` and `Issue` objects around, never raw rows or raw
  text.** Raw text is turned into objects once, where it enters the program
  (`read_subscribers`, `read_issue` / `parse_issue`); every other function
  takes the objects (or one of their fields).
- **Data from outside goes through the model before any code uses it.**
  Anything the program did not write itself (a CSV from marketing, a form,
  another program) is checked by its Pydantic model at the edge; a row the
  model refuses is reported with its reason and never reaches the logic.
- **Report every problem with its row.** Reading a file never stops at the
  first bad row: it returns the good records **and** every problem (row,
  field, what is wrong), and the command prints them all, then a count.
- **No traceback for a user's mistake.** A bad row, a missing file or
  wrong columns is the user's mistake, not a bug: print one plain sentence
  that says what is wrong and what to do next. Bad rows exit with `1`; a
  file that cannot be used at all (no file, wrong columns) exits with `2`.
- **Handle each status on purpose.** Every status code a server can send
  has a chosen answer (a `422` shows the server's message, a `404` says the
  id is unknown, no connection says the practice server is not running and
  how to start it, a `409` shows the server's message).
- **Retry only what can succeed later.** No connection, a timeout, a `429`
  or a `5xx` is tried again, at most 3 tries in all, each wait longer than
  the last (`RETRY_WAITS` in `send.py`). **Never retry any other 4xx**: the
  same request gets the same answer. Every try has a deadline
  (`SEND_TIMEOUT`).
- **Every send has an idempotency key**, made from the issue and the
  recipient (`issue-01/ayesha@example.com`), sent as the `Idempotency-Key`
  header. The same key twice sends one email, so a retry or a second run
  never sends twice; the same key with a different email gets a `409`.
- **Only the commands module prints.** Every other module returns values;
  `commands.py` decides what to show.
- The tests are **pytest tests** in `tests/`.
  Each behavior gets its own `test_...` function, named for the behavior
  it checks. Add a new behavior by adding a new test, not a new script.
- **I decide the test cases and their answers.** Never change an expected
  answer to make a test pass. If you think an answer is wrong, stop and
  tell me. Cases the agent proposes are marked `# Claude's case` until I
  confirm them.
- Clear names over clever code. Short comments only where the *why* is not
  obvious.

## 8. Git workflow

- Remote: public GitHub repo `AimonShakil/laxisource-mailroom`, default
  branch `main`. Do not create new repos.
- **Every change goes on a branch and arrives as a pull request.** Never
  commit straight to `main`: start each change with `git switch -c <name>`,
  push the branch, and open a pull request with `gh pr create` that says
  what changed, why, and how it was tested. The agent never merges a pull
  request; Aimon reviews and merges.
- **The checks must pass before a merge.** Every pull request runs
  `.github/workflows/checks.yml` on GitHub (`uv sync`, `pytest`,
  `pyright`, `ruff check`, and `mailroom check` on every file in
  `issues/`). `main` is protected: nothing reaches it without a pull
  request whose `checks` job has passed. A red check is read and fixed,
  never skipped.
- Small commits with clear messages. Check `git status` and `git diff`
  before committing.
- Commit and push after every step (once the three checks pass).
- **A pull request shows its evidence.** Fill in every section of
  `.github/pull_request_template.md` (What changed, Why, Evidence, Risk).
  Evidence is the real output of `uv run pytest`, `uv run pyright` and
  `uv run mailroom check issues/issue-01.md`, pasted exactly as printed
  from a run on the branch, never typed from memory or summarized.
- **`.github/CODEOWNERS` flags the risky paths** (`AGENTS.md`, `REVIEW.md`,
  the workflows, `pyproject.toml`, `send.py`, `.claude/settings.json`, `tests/`, and CODEOWNERS
  itself) as Aimon's. A code owner review is **not** required on `main`:
  pull requests are opened as Aimon, and nobody can approve their own.
- **A reviewer reads [REVIEW.md](REVIEW.md)** before merging: the rules no
  test can catch come first, then the checks CI runs.
- Tag the end of each chapter (for example `ch13`).
- The repo is **public**: never commit secrets, `.env` files or real
  personal data.

## 9. Updating this file

When a lesson is finished, update the table in section 2. When a rule
changes, update it here so the next session (human or agent) starts with
the right picture.
