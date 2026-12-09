# Plan: CLM-204 Stop paying duplicate claim lines

This plan implements `spec.md` (approved for build). It follows the spec's sections 2 to 6.

## 1. Files that change

| File | Change | Spec |
|---|---|---|
| `claims_intake/models.py` | Add the outcome `PEND` next to PAY, DENY, REJECT and ADJUSTMENT | R2, section 6 |
| `claims_intake/history.py` | Add `PaidHistory.matching_lines(line)`: the paid lines with the same member, billing provider, date of service and procedure code, sorted by claim ID, then line number | Match definition, R4 |
| `claims_intake/adjudication.py` | Add the duplicate check to `process_claim_line`, after today's denial for a claim ID and line number already processed, and before the line is added to paid history | R1 to R4, section 5 |
| `README.md` | Add PEND to the table of outcomes | Section 6 |
| `tests/test_clm_204_duplicate_claim_lines.py` (new) | AT-1 to AT-4 | Section 4 |

No change to `claims_intake/app.py`, `claims_intake/static/style.css`, `claims_intake/validation.py`, `claims_intake/loader.py`, `tests/helpers.py`, any existing test, or any file in `data/`.

## 2. Order of work

| Step | File and function | What it does | Requirements | Rows |
|---|---|---|---|---|
| 1 | `tests/test_clm_204_duplicate_claim_lines.py` | Write AT-1 to AT-4 (section 3). Run them and see all four fail | R1, R2, R4 | 1, 2, 3, 6 |
| 2 | `claims_intake/models.py`: constant `PEND` | One line, with a comment in the style of the other outcomes | R2 | 2, 3, 7 |
| 3 | `claims_intake/history.py`: `PaidHistory.matching_lines(line)` | Filters the paid lines on the four match fields only. No time limit, and lines on the same claim are included. Returns them sorted by claim ID, then line number, so the first one is the line a reason names | Match definition, R4 | 1, 2, 3, 6, 7, 8 |
| 4 | `claims_intake/adjudication.py`: `process_claim_line` | After the existing denial: a new line with modifier 76 or 77 is not checked. Otherwise get the matching paid lines. With none, the line is paid as today. If any match has the same units and charge amount, DENY, naming the first of those. If none has, PEND, naming the first match. A denied or pended line is not added to paid history | R1, R2, R3, R4 | 1 to 8 |
| 5 | `README.md` | Add the PEND row to the table of outcomes | R2 | |
| 6 | Run `python -m unittest` | The 12 existing tests and AT-1 to AT-4 pass | All | |

The order of the checks in `process_claim_line` stays: reject an incomplete or invalid line, pass a replacement or void to adjustment processing, deny a claim ID and line number already processed, then the new duplicate check, then pay.

Reasons, exactly as in the spec:
- DENY: `Exact duplicate claim/service (reason code 18) of paid claim <claim ID> line <line number>`
- PEND: `Suspect duplicate of paid claim <claim ID> line <line number>`

## 3. Tests to write first

File: `tests/test_clm_204_duplicate_claim_lines.py`, one `unittest.TestCase` class. Each test starts from a fresh `sample_history()`. New lines are built with `make_line()`, with every match field set from the row in `data/new_claim_lines.csv`. These four tests and no others.

| Test function | Covers | What it does | Helpers |
|---|---|---|---|
| `test_at1_r1_exact_copy_of_paid_office_visit_is_denied` | AT-1, R1, row 1 | Processes CLM-2027-0101 (M1001, 1900000011, 2027-01-15, 99213, 1 unit, 150.00). Expects DENY, the reason naming CLM-2027-0001 line 1, and 4 paid lines for M1001 | `sample_history`, `make_line` |
| `test_at2_r2_copy_with_different_units_is_pended` | AT-2, R2, row 3 | Processes CLM-2027-0105 (M1002, 1900000033, 2027-01-12, 97110, 3 units, 120.00). Expects PEND, the reason naming CLM-2027-0005 line 1, and 4 paid lines for M1002 | `sample_history`, `make_line` |
| `test_at3_r4_two_exact_matches_deny_names_the_lower_claim_id` | AT-3, R4, row 6 | Processes CLM-2027-0103 (M1001, 1900000022, 2027-01-15, 71046, modifier 76, 1 unit, 90.00) and expects PAY. Then processes a line with the same fields, no modifier and a new claim ID. Expects DENY, the reason naming CLM-2027-0002 line 1 | `sample_history`, `make_line` |
| `test_at4_r2_screen_shows_pended_line_and_its_reason` | AT-4, R2, row 2 | Through the screen, processes CLM-2027-0102 line 1. Expects the page to show the status PEND, the reason naming CLM-2027-0001 line 1, and "4 paid lines" | `make_screen` |

## 4. Risks: what existing behavior could break

- **The order of the checks.** If the duplicate check is placed before the reject, adjustment or already-processed checks, those outcomes change. CLM-2027-0108 (claim frequency code 7) matches paid line CLM-2027-0008 and must stay ADJUSTMENT. No existing test catches a misplaced check, because the existing tests use a member with no paid lines. This is checked after the build (section 5).
- **Paid history changed by a DENY or a PEND.** AT-1, AT-2 and AT-4 check that the member still has 4 paid lines.
- **The existing tests.** `make_line()` builds a line for M1004, who has no paid lines, so those lines are still paid. No existing test is expected to change.
- **The screen.** PEND has no style rule of its own and is shown in amber. "Process all" now gives DENY or PEND for CLM-2027-0101, 0102 and 0105 in place of PAY. That is the intended change.
- **"Lowest claim ID"** is a plain text comparison. That is correct for the fixed-width claim IDs in `data/`.

## 5. Proof: how we will know it works

1. Before any change, `python -m unittest` runs 12 tests and ends with `OK`.
2. After step 1, the four new tests fail and the 12 existing tests pass.
3. After step 6, `python -m unittest` runs 16 tests and ends with `OK`. No existing test was edited.
4. `git diff --stat` shows only the five files in section 1.
5. Verification after the build, with a test added where a case has none:
   - decision table rows 4, 5, 7 and 8
   - the order of the checks, with lines that do match a paid line: CLM-2027-0108 stays ADJUSTMENT, an invalid copy of CLM-2027-0101 is rejected with today's reason, and a claim ID and line number already processed is denied with today's reason
6. On the screen: process CLM-2027-0101 and see DENY, process CLM-2027-0102 and see PEND in amber, each with its reason and 4 paid lines for Dana Brooks.
