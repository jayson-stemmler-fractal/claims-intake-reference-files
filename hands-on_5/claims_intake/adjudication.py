"""The business rules that decide what happens to a new claim line."""

from claims_intake.history import PaidHistory
from claims_intake.models import (
    ADJUSTMENT,
    DENY,
    FREQUENCY_ORIGINAL,
    PAY,
    PEND,
    REJECT,
    ClaimLine,
    Decision,
)
from claims_intake.validation import find_problem

# Modifiers that show a procedure was repeated on purpose: such a line is not checked for duplicates.
REPEAT_PROCEDURE_MODIFIERS = {"76", "77"}


def find_duplicate(line: ClaimLine, history: PaidHistory) -> Decision | None:
    """Compare a new original line with paid history (CLM-204, R1 to R4).

    Returns DENY for an exact duplicate, PEND for a suspect duplicate, or None when the
    line is not a duplicate. Any match with the same units and charge amount makes the
    line an exact duplicate. The reason names the first qualifying paid line, by claim ID
    then line number.
    """
    if REPEAT_PROCEDURE_MODIFIERS.intersection(line.modifiers):
        return None

    matches = history.matching_lines(line)
    if not matches:
        return None

    exact = [
        paid
        for paid in matches
        if paid.units == line.units and paid.charge_amount == line.charge_amount
    ]
    if exact:
        first = exact[0]
        return Decision(
            DENY,
            "Exact duplicate claim/service (reason code 18) of paid claim "
            f"{first.claim_id} line {first.line_number}",
        )

    first = matches[0]
    return Decision(
        PEND,
        f"Suspect duplicate of paid claim {first.claim_id} line {first.line_number}",
    )


def process_claim_line(line: ClaimLine, history: PaidHistory) -> Decision:
    """Decide the outcome for one new claim line, and record it if it is paid."""
    problem = find_problem(line)
    if problem:
        return Decision(REJECT, problem)

    # Replacements and voids are handled by adjustment processing, not here.
    if line.claim_frequency_code != FREQUENCY_ORIGINAL:
        return Decision(
            ADJUSTMENT,
            f"Passed to adjustment processing for claim {line.original_claim_id}",
        )

    if history.has_claim_line(line.claim_id, line.line_number):
        return Decision(DENY, "This claim ID and line number was already processed")

    duplicate = find_duplicate(line, history)
    if duplicate:
        return duplicate

    history.add(line)
    return Decision(PAY)
