# Intent: CLM-204 Stop paying duplicate claim lines

(sources: `docs/CLM-204_user_story.md`, `docs/requirements_extract.md` section 3.4, BR-1 to BR-4, product owner interview)

## Problem

Claims Intake checks only one thing before it pays a claim line: whether that claim ID and
line number was processed before. A provider's billing system sometimes sends the same
service again under a new claim ID, and Claims Intake pays it a second time. Today the
recovery team finds these payments by audit, after the money has gone out, and then has to
get it back.

## Proposed outcome

Before Claims Intake pays a new professional claim line, it compares the line with paid
history.

- **A match.** A new line matches a paid line when all four of these are the same: member,
  billing provider, date of service and procedure code. No other field counts toward a match.
- **Exact duplicate: deny.** The new line matches a paid line, and its units and its charge
  amount are both the same as the paid line's. The outcome is DENY. The reason gives claim
  adjustment reason code 18, "Exact duplicate claim/service", and names the paid claim.
- **Suspect duplicate: pend.** The new line matches a paid line, but its units or its charge
  amount differ. The outcome is a new one, PEND. The reason names the paid claim it matches.
  A pended line is not added to paid history. A claims examiner reviews it outside Claims
  Intake.
- **Repeat procedure: pay.** A new line billed with modifier 76 or 77 is not a duplicate and
  is paid. Only the new line's modifiers are looked at. Modifiers on the paid line do not
  matter.
- **Other modifiers do not count.** A line with any other modifier, such as 59, RT, LT, 26,
  TC or 91, is treated the same as a line without it.
- **More than one match.** If any matching paid line is an exact duplicate, the new line is
  denied. If none is exact, it is pended. When several paid lines qualify, the reason names
  the one with the lowest claim ID.
- **What the line is compared with.** Paid lines only. Pended, denied and rejected lines are
  not compared. A line counts as soon as it is paid, including a line on the same claim. All
  paid history counts, with no time limit, including paid lines that were later replaced or
  voided.
- **From when.** Every line processed after release, whatever its date of service.

A line that is not a duplicate is paid as it is today.

Example (requirements extract, 3.4.4): Dana Brooks (M1001) had an office visit, procedure
code 99213, at Riverside Family Clinic on January 15, 2027, billed at $150.00 and paid on
claim CLM-2027-0001. The same visit sent again at $150.00 under a new claim ID is denied.
Sent again at $175.00, it is pended. An office visit on January 22, 2027 is paid. A second
chest X-ray on January 15, billed with modifier 76, is paid.

## Affected users and systems

- Claims operations and the recovery team, who have fewer duplicate payments to find and
  recover.
- Claims examiners, who review pended lines outside Claims Intake.
- Providers, who get a denial with reason code 18 for an exact copy of a line already paid.
- Claims Intake: the rules that decide the outcome of a claim line, and the screen, which
  shows the new PEND outcome and its reason.
- No other system needs to be told in this change.

## Constraints

- The checks that reject an incomplete or invalid line still run first.
- Replacement and void claims (claim frequency code 7 or 8) still go to adjustment
  processing, with no duplicate check.
- The existing denial for a claim ID and line number already processed stays as it is and
  runs before the new check.
- The screen does not change, other than showing the new outcome and its reason.
- Standard library only. Made-up data only. The files in `data/` do not change.

## Out of scope

- BR-5: other modifiers that can show a service is separate (91, RT, LT, 26, TC, 59).
- BR-6: finding and recovering duplicates paid before this check existed.
- Keeping track in paid history of lines that were later replaced or voided.
- Examiner actions on the screen, the examiner work queue, remittance to the provider,
  reports and provider notices.
- Institutional claims.
- Matching on other fields, such as place of service.

## Open questions

- The exact wording of the DENY and PEND reasons. Should they give the line number of the
  paid line as well as its claim ID?
- If two paid lines on the same claim both qualify, which one does the reason name?
