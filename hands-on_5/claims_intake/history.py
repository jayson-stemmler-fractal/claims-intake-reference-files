"""Paid history: the claim lines that have already been paid."""

from claims_intake.models import ClaimLine


class PaidHistory:
    """Holds the paid claim lines in memory and answers questions about them."""

    def __init__(self, lines: list[ClaimLine] | None = None):
        self._lines: list[ClaimLine] = list(lines or [])

    def add(self, line: ClaimLine) -> None:
        """Record a line that has been paid."""
        self._lines.append(line)

    def has_claim_line(self, claim_id: str, line_number: int) -> bool:
        """Say whether this claim ID and line number has already been paid."""
        return any(
            paid.claim_id == claim_id and paid.line_number == line_number
            for paid in self._lines
        )

    def matching_lines(self, line: ClaimLine) -> list[ClaimLine]:
        """Return the paid lines with the same member, billing provider, date of service
        and procedure code as this line, sorted by claim ID, then line number.

        No other field counts, there is no time limit, and lines on the same claim are
        included.
        """
        matches = [
            paid
            for paid in self._lines
            if paid.member_id == line.member_id
            and paid.billing_provider_npi == line.billing_provider_npi
            and paid.date_of_service == line.date_of_service
            and paid.procedure_code == line.procedure_code
        ]
        return sorted(matches, key=lambda paid: (paid.claim_id, paid.line_number))

    def lines_for_member(self, member_id: str) -> list[ClaimLine]:
        """Return a member's paid lines, newest date of service first."""
        lines = [paid for paid in self._lines if paid.member_id == member_id]
        return sorted(
            lines,
            key=lambda paid: (paid.date_of_service, paid.claim_id, paid.line_number),
            reverse=True,
        )

    def __len__(self) -> int:
        return len(self._lines)
