# CLAUDE.md

Project instructions for Claude Code in this repository.

## Commands

Run from the repo root. On a Mac, use `python3` in place of `python`.

```
python -m unittest                            # all tests
python -m unittest tests.test_adjudication    # one test file
python -m claims_intake.app [port]            # the screen, at http://localhost:8000 by default
```

## Rules

- Standard library only, for the application and the tests. Do not add packages.
- All data in this repo is made up. Never add real member, provider or claim data.
- Never write member IDs or member names to logs, and never print them.

## Verifying your work

Run `python -m unittest` before saying a task is done, and show the output. A healthy run
ends with `OK`. If a test fails, fix the code, not the test.

## Tests

- Use `unittest`. One behavior per test, with a test name that says what is expected.
- When a test covers a numbered requirement, put the requirement number in the test name.
- Build claim lines and paid history with the helpers in `tests/helpers.py` and the sample
  data in `data/`.

## Gotchas

- Processing a line as PAY adds it to the paid history that was passed in. Give each test a
  fresh `sample_history()`.
- `make_line()` builds a line for member M1004, who has no paid lines. Set the fields a
  test needs.
- Tests count rows in `data/*.csv`. Check the tests before changing the sample data.
