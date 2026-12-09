# Spec: CLM-204 Stop paying duplicate claim lines

## 1. Summary

Before paying a new original professional claim line, Claims Intake compares it with paid history.
An exact copy of a paid line is denied with reason code 18. A near copy gets a new outcome, PEND, for a claims examiner to review.
A line billed with modifier 76 or 77, and a line that matches no paid line, is paid as it is today.

## 2. Requirements

A **match** is a paid line with the same member, billing provider, date of service and procedure code as the new line. No other field counts. The check runs only on a line that passes today's checks, is an original claim (claim frequency code 1), and is not denied today for a claim ID and line number already processed. It compares the line with all of paid history: no time limit, lines on the same claim included, and paid lines that were later replaced or voided included. It applies to every line processed after release, whatever its date of service.

| ID | Requirement | How to tell it passes | Source |
|---|---|---|---|
| R1 | A new line that matches a paid line, with the same units and the same charge amount, is denied. | The outcome is DENY. The reason reads "Exact duplicate claim/service (reason code 18) of paid claim <claim ID> line <line number>". Paid history does not change. | BR-1, BR-2; intent "Exact duplicate: deny" |
| R2 | A new line that matches a paid line, with different units or a different charge amount, is pended. | The outcome is PEND, a new outcome. The reason reads "Suspect duplicate of paid claim <claim ID> line <line number>". Paid history does not change. The screen shows the PEND status and the reason. | BR-1, BR-3; intent "Suspect duplicate: pend" |
| R3 | A new line billed with modifier 76 or 77 is not checked for duplicates. Any other modifier on the new line, and every modifier on the paid line, is ignored. | A line with 76 or 77 that matches a paid line is paid. The same line with modifier 59, or with no modifier, is denied or pended under R1, R2 or R4. | BR-4; intent "Repeat procedure: pay", "Other modifiers do not count" |
| R4 | When a new line matches more than one paid line, it is denied if any of them is an exact duplicate, and pended if none is. The reason names the paid line with the lowest claim ID among the lines that lead to that outcome, and on that claim the lowest line number. | The outcome follows the rule. The reason names the lowest qualifying claim ID and, on that claim, the lowest line number. | Intent "More than one match" |

## 3. Decision table

The examples use the files in `data/`: new lines are CLM-2027-01xx and paid lines are CLM-2027-00xx. Where an example needs a line that is not in the files, it is built from the files' values.

| # | Case | Example | Expected result | Req |
|---|---|---|---|---|
| 1 | One match, same units and charge | CLM-2027-0101: Dana Brooks, office visit 99213, Riverside Family Clinic, 01/15/2027, 1 unit, $150.00. Paid line CLM-2027-0001 is the same | DENY, "Exact duplicate claim/service (reason code 18) of paid claim CLM-2027-0001 line 1" | R1 |
| 2 | One match, different charge | CLM-2027-0102: the same visit at $175.00. CLM-2027-0001 was $150.00 | PEND, "Suspect duplicate of paid claim CLM-2027-0001 line 1" | R2 |
| 3 | One match, different units | CLM-2027-0105: Luis Ortega, therapeutic exercise 97110, Lakeview Physical Therapy, 01/12/2027, 3 units, $120.00. CLM-2027-0005 was 2 units, $80.00 | PEND, "Suspect duplicate of paid claim CLM-2027-0005 line 1" | R2 |
| 4 | Match, and the new line has modifier 76 or 77 | CLM-2027-0103: Dana Brooks, chest X-ray 71046, Oakmont Imaging Center, 01/15/2027, modifier 76. It matches CLM-2027-0002. Also CLM-2027-0107 with modifier 77, which matches CLM-2027-0009 | PAY | R3 |
| 5 | Match, and the new line has only another modifier | CLM-2027-0101 billed with modifier 59 | DENY, as row 1 | R3 |
| 6 | Several matches, at least one exact | After CLM-2027-0103 is paid, a new line for Dana Brooks, 71046, Oakmont Imaging Center, 01/15/2027, no modifier, 1 unit, $90.00. It matches CLM-2027-0002 and CLM-2027-0103 exactly | DENY, "Exact duplicate claim/service (reason code 18) of paid claim CLM-2027-0002 line 1" | R4 |
| 7 | Several matches, none exact | The line in row 6 at $95.00 | PEND, "Suspect duplicate of paid claim CLM-2027-0002 line 1" | R4 |
| 8 | One of the four match fields differs | CLM-2027-0106: Luis Ortega, 97110, 01/12/2027, but billed by Riverside Family Clinic, not Lakeview Physical Therapy. Also CLM-2027-0104, the office visit on 01/22/2027 | PAY, as today | R1, R2 |

## 4. Acceptance tests

Four tests, written in business terms. Every one starts from the sample data. Each test name includes its acceptance test ID and requirement ID. The test file is named in section 6.

**AT-1 (rule, R1): an exact copy of a paid office visit is denied (row 1)**
- Given Dana Brooks's office visit (99213) at Riverside Family Clinic on 01/15/2027, 1 unit at $150.00, was paid on claim CLM-2027-0001
- When claim CLM-2027-0101 arrives for the same visit, 1 unit at $150.00
- Then the line is denied with the reason "Exact duplicate claim/service (reason code 18) of paid claim CLM-2027-0001 line 1", and Dana Brooks still has 4 paid lines

**AT-2 (rule, R2): a copy with different units is pended (row 3)**
- Given Luis Ortega's therapeutic exercise (97110) at Lakeview Physical Therapy on 01/12/2027, 2 units at $80.00, was paid on claim CLM-2027-0005
- When claim CLM-2027-0105 arrives for the same service, 3 units at $120.00
- Then the line is pended with the reason "Suspect duplicate of paid claim CLM-2027-0005 line 1", and Luis Ortega still has 4 paid lines

**AT-3 (rule, R4): with two exact matches, the denial names the lower claim ID (row 6)**
- Given Dana Brooks's chest X-ray (71046) at Oakmont Imaging Center on 01/15/2027, 1 unit at $90.00, was paid on claim CLM-2027-0002, and claim CLM-2027-0103 for a second X-ray that day, billed with modifier 76, has been paid
- When a new claim arrives for a chest X-ray for Dana Brooks at Oakmont Imaging Center on 01/15/2027, no modifier, 1 unit at $90.00
- Then the line is denied with the reason "Exact duplicate claim/service (reason code 18) of paid claim CLM-2027-0002 line 1"

**AT-4 (screen, R2): the screen shows a pended line and its reason (row 2)**
- Given the screen is showing the sample incoming lines, and Dana Brooks has 4 paid lines
- When the user processes claim CLM-2027-0102, line 1, the office visit on 01/15/2027 at $175.00
- Then the line's status reads PEND, the message reads "Suspect duplicate of paid claim CLM-2027-0001 line 1", and the page still shows 4 paid lines for Dana Brooks

## 5. Must not change

- An incomplete or invalid line is rejected first, with today's reasons.
- A replacement or void line (claim frequency code 7 or 8) goes to adjustment processing with no duplicate check. CLM-2027-0108 stays ADJUSTMENT although it matches CLM-2027-0008.
- A claim ID and line number already in paid history is denied with today's reason, before the duplicate check.
- A paid line is added to paid history at once. Lines with any other outcome, now including PEND, are not added.
- The screen's layout and the message for a paid line.
- All existing tests pass unchanged, and the files in `data/` are unchanged.

## 6. Files and interfaces affected

- `claims_intake/models.py`: the new PEND outcome
- `claims_intake/history.py`: `PaidHistory` gains a way to find the paid lines that match a new line
- `claims_intake/adjudication.py`: `process_claim_line` adds the duplicate check
- `README.md`: PEND in the table of outcomes
- `tests/test_clm_204_duplicate_claim_lines.py` (new): AT-1 to AT-4
- No change is expected to `claims_intake/app.py` or `claims_intake/static/style.css`. The screen already shows the reason for any outcome other than PAY, and shows an outcome with no style of its own in amber.

## 7. Out of scope

- BR-5: other modifiers that can show a service is separate (91, RT, LT, 26, TC, 59)
- BR-6: finding and recovering duplicates paid before this release
- Keeping track in paid history of lines that were later replaced or voided
- Examiner actions on the screen, the examiner work queue, remittance to the provider, reports and provider notices
- Institutional claims
- Matching on any other field, such as place of service

## 8. Open questions

None.

## Review and approval

Reviewed by the product owner (Claims Operations) and the tech lead.

- Confirmed: the wording of the DENY and PEND reasons, which give the paid claim ID and line number.
- Confirmed: when two paid lines on the same claim both qualify, the reason names the lower line number.
- The four acceptance tests are the agreed check for the build. The other decision table rows are checked in verification after the build, with a test added where a row has none.

Status: approved for build.
