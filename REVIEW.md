# REVIEW.md: what a reviewer checks in Mailroom

Every rule here comes from [AGENTS.md](AGENTS.md). This file only sorts
them for a reviewer reading a pull request.

The CI job (`.github/workflows/checks.yml`) runs `pytest`, `pyright`,
`ruff check` and `mailroom check` on every pull request. A green check
proves those four things. It does **not** prove the rules in Part 1: a
pull request can pass every check and still break all of them. So read
Part 1 first, with the diff open.

## Part 1: rules no test can catch (read the diff for these)

### Learning

- [ ] **Only concepts from the table.** Every piece of Python in the diff
      uses only what AGENTS.md section 2 lists as covered. Look hard for
      the "Not covered yet" list: `open()`, `.splitlines()`, `csv`,
      `datetime` with a time of day, `model_dump`, `enumerate()`,
      `continue`, plain (non-async) `with`, our own generators, context
      managers or decorators.
- [ ] **New concept taught first.** If something new appears, Aimon
      predicted and ran it on a tiny example first, and the diff adds it
      to the table in AGENTS.md section 2.
- [ ] **Simpler wins.** A "better" solution that needs a new concept was
      not picked over one that uses known concepts.

### Tests and their answers

- [ ] **No expected answer was changed to make a test pass.** Compare
      every `assert` line that changed. An expected value that moved is a
      question for Aimon, not a fix.
- [ ] **Claude's cases are marked.** A test case the agent proposed
      carries `# Claude's case` until Aimon confirms it.
- [ ] **One test per behavior**, named for the behavior it checks. A new
      behavior got a new `test_...` function, not a script.
- [ ] **A new behavior has a test at all.** CI can only run tests that
      exist; code with no test passes by default.

### Safety and privacy (the repo is public)

- [ ] **No real email address** anywhere: code, tests, data, issues, the
      PR text. Test data uses `@example.com`; practice sends use
      `@resend.dev`.
- [ ] **No secrets.** No API key, no `.env` file, no token in code, tests
      or commits. Git keeps history, so a key removed later is still
      public.
- [ ] **The practice server stays the default.** `resend.api_url` is set
      from `api_base(os.environ.get("RESEND_API_URL"))`; nothing points at
      the real `https://api.resend.com` by default.
- [ ] **Environment is read only in `commands.py`**, and only
      `RESEND_API_URL`. Any other variable needs Aimon's yes first.

### Where code lives

- [ ] **One module per job.** New code sits in the module whose job it
      is (subscribers, dates, checks, issue, send, report, commands). A new
      job gets a new module.
- [ ] **Only `commands.py` prints.** No `print` in any other module; they
      return values.
- [ ] **Only `commands.py` reads today's date**, and only when
      `--run-date` was not given. The logic takes the run date as a
      parameter.
- [ ] **Objects, not raw text.** Functions pass `Subscriber` and `Issue`
      objects (or their fields), never raw rows or raw text, after
      `read_subscribers` / `read_issue`.

### Errors and data from outside

- [ ] **Validated at the edge.** Anything the program did not write (a
      CSV, a server reply, `sent.json`) goes through its Pydantic model
      before any code uses it.
- [ ] **Never fail silently.** No `except` block turns an error into a
      default value (`0`, `""`, `None`). No bare `except:`. No `pass`
      hiding a problem.
- [ ] **Every problem with its row.** Reading a file collects every bad
      row (row, field, what is wrong) and keeps going; it does not stop at
      the first.
- [ ] **No traceback for a user's mistake.** A bad row, missing file or
      wrong columns prints one plain sentence: what is wrong, what to do
      next. Bad rows exit `1`; a file that cannot be used exits `2`.

### Sending

- [ ] **Each status handled on purpose.** Every status code the server can
      send has a chosen answer (`422` shows the server's message, `404`
      says the id is unknown, `409` shows the server's message, no
      connection says how to start the practice server).
- [ ] **Retry only what can succeed later**: no connection, a timeout, a
      `429` or a `5xx`. Never any other `4xx`. At most 3 tries, each wait
      longer than the last (`RETRY_WAITS`).
- [ ] **Every try has a deadline** (`SEND_TIMEOUT`), and every async
      network call has one too.
- [ ] **Every send has an idempotency key** made from the issue and the
      recipient (`issue-01/ayesha@example.com`).
- [ ] **Every async call is awaited**, unless it is handed to
      `asyncio.gather`.

### Types and style

- [ ] **The call was fixed, not the hint.** If a type hint changed, Aimon
      decided the function's contract should change. A hint loosened just
      to quiet pyright is a red flag.
- [ ] **No `cast(...)` to silence the checker** where a real check
      (a model, a type guard) belongs.
- [ ] **Money is whole cents in an `int`**, never a `float`.
- [ ] **Clear names over clever code.** Short comments only where the
      *why* is not obvious. Small, pure functions where possible.

### Tools and process

- [ ] **Packages added with `uv add`, and only after asking.** Check
      `pyproject.toml` and `uv.lock` for anything new.
- [ ] **On a branch, not `main`.** The agent never merges; Aimon does.
- [ ] **The PR template is filled in**: What changed, Why, Evidence, Risk.
- [ ] **The evidence is real.** The pasted output of `uv run pytest`,
      `uv run pyright` and `uv run mailroom check issues/issue-01.md`
      matches what CI printed for this branch (same test count, same
      `0 errors`). Typed-from-memory or summarized output is sent back.
- [ ] **AGENTS.md is up to date.** A new rule, command, module or lesson
      is written into AGENTS.md in the same pull request.

## Part 2: what the checks catch (confirm they are green)

These run on every pull request. The reviewer does not redo them, only
confirms the `checks` job passed. A red check is read and fixed, never
skipped.

| Check | What it proves |
| ----- | -------------- |
| `uv sync` | the locked dependencies install |
| `uv run pytest -v` | every test that exists passes |
| `uv run pyright` | strict mode, `0 errors`: every call matches its type hints |
| `uv run ruff check` | the linter's rules pass |
| `uv run mailroom check` on every file in `issues/` | each issue follows [docs/email-rules.md](docs/email-rules.md) |

Green means "nothing these four tools look for is wrong". It never means
"the rules in Part 1 hold".
