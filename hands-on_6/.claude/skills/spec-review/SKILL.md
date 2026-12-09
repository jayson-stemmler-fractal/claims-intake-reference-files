---
name: spec-review
description: Review the changes on this branch against the approved spec. Reports only gaps that affect correctness or the spec.
disable-model-invocation: true
context: fork
background: false
---

Review the changes on this branch against the approved spec. You did not write this code. Do not change any file.

1. Read `spec.md` and `CLAUDE.md`.
2. Read the changes with `git diff main...HEAD -- . ':!*.md'` and open the changed files where you need more context.
3. For every requirement and every decision table row in `spec.md`, check that the code does what it says, and name the test that proves it or say "no test".
4. Check the "Must not change" list in `spec.md` and the project rules in `CLAUDE.md` against the changes.

Report:
- A table of findings: what is wrong or missing, the file and line, the requirement or row it affects, and how serious it is (high, medium or low).
- Only gaps that affect correctness or the spec. Do not report style, naming or wording.
- If you find no gaps, say so in one line.
