"""CLM-204 verification tests (spec.md sections 3 and 5).

Decision table rows 4, 5, 7 and 8, which have no acceptance test, and three of the
"Must not change" rules, each checked with a line that also matches a paid line.
"""

import unittest
from dataclasses import replace
from datetime import date
from decimal import Decimal

from claims_intake.adjudication import process_claim_line
from claims_intake.loader import load_new_claim_lines
from claims_intake.models import ADJUSTMENT, DENY, PAY, PEND, REJECT
from tests.helpers import make_line, sample_history


def sample_line(claim_id: str):
    """Return line 1 of a claim in data/new_claim_lines.csv."""
    for line in load_new_claim_lines():
        if line.claim_id == claim_id and line.line_number == 1:
            return line
    raise LookupError(f"{claim_id} line 1 is not in data/new_claim_lines.csv")


# Dana Brooks's chest X-ray at Oakmont Imaging Center on 01/15/2027 (decision table rows 6 and 7).
CHEST_XRAY = dict(
    member_id="M1001",
    billing_provider_npi="1900000022",
    date_of_service=date(2027, 1, 15),
    procedure_code="71046",
    units=1,
    place_of_service="22",
)


class DecisionTableVerificationTests(unittest.TestCase):
    def setUp(self):
        self.history = sample_history()

    def test_row4_r3_matching_line_with_modifier_76_or_77_is_paid(self):
        """Row 4, R3: CLM-2027-0103 (76) matches CLM-2027-0002, CLM-2027-0107 (77) matches CLM-2027-0009."""
        for claim_id, modifier in (("CLM-2027-0103", "76"), ("CLM-2027-0107", "77")):
            with self.subTest(claim_id=claim_id):
                history = sample_history()
                line = sample_line(claim_id)
                self.assertEqual(line.modifiers, (modifier,))
                self.assertTrue(history.matching_lines(line))

                decision = process_claim_line(line, history)

                self.assertEqual(decision.outcome, PAY)

    def test_row5_r3_matching_line_with_only_modifier_59_is_denied_as_row_1(self):
        """Row 5, R3: CLM-2027-0101 billed with modifier 59 is denied, as row 1."""
        line = replace(sample_line("CLM-2027-0101"), modifiers=("59",))

        decision = process_claim_line(line, self.history)

        self.assertEqual(decision.outcome, DENY)
        self.assertEqual(
            decision.reason,
            "Exact duplicate claim/service (reason code 18) of paid claim CLM-2027-0001 line 1",
        )

    def test_row7_r4_several_matches_none_exact_pends_naming_the_lower_claim_id(self):
        """Row 7, R4: after CLM-2027-0103 is paid, the row 6 line at $95.00 is pended."""
        repeat_xray = sample_line("CLM-2027-0103")
        self.assertEqual(process_claim_line(repeat_xray, self.history).outcome, PAY)

        new_line = make_line(
            claim_id="CLM-2027-0111",
            modifiers=(),
            charge_amount=Decimal("95.00"),
            **CHEST_XRAY,
        )
        decision = process_claim_line(new_line, self.history)

        self.assertEqual(decision.outcome, PEND)
        self.assertEqual(decision.reason, "Suspect duplicate of paid claim CLM-2027-0002 line 1")

    def test_row8_r1_r2_line_differing_in_one_match_field_is_paid(self):
        """Row 8, R1, R2: CLM-2027-0106 (other billing provider) and CLM-2027-0104 (other date) are paid."""
        for claim_id in ("CLM-2027-0106", "CLM-2027-0104"):
            with self.subTest(claim_id=claim_id):
                history = sample_history()
                line = sample_line(claim_id)

                decision = process_claim_line(line, history)

                self.assertEqual(decision.outcome, PAY)


class MustNotChangeVerificationTests(unittest.TestCase):
    def setUp(self):
        self.history = sample_history()

    def test_invalid_line_matching_a_paid_line_is_still_rejected_with_todays_reason(self):
        """An invalid copy of CLM-2027-0001 (0 units) is rejected before the duplicate check."""
        line = replace(sample_line("CLM-2027-0101"), units=0)
        self.assertTrue(self.history.matching_lines(line))

        decision = process_claim_line(line, self.history)

        self.assertEqual(decision.outcome, REJECT)
        self.assertEqual(decision.reason, "Units must be 1 or more")

    def test_replacement_claim_matching_a_paid_line_still_gets_adjustment(self):
        """CLM-2027-0108 stays ADJUSTMENT although it matches CLM-2027-0008."""
        line = sample_line("CLM-2027-0108")
        self.assertTrue(self.history.matching_lines(line))

        decision = process_claim_line(line, self.history)

        self.assertEqual(decision.outcome, ADJUSTMENT)
        self.assertEqual(
            decision.reason, "Passed to adjustment processing for claim CLM-2027-0008"
        )

    def test_claim_line_already_processed_and_matching_a_paid_line_is_denied_with_todays_reason(self):
        """CLM-2027-0001 line 1 sent again is denied as already processed, not as a duplicate."""
        line = replace(sample_line("CLM-2027-0101"), claim_id="CLM-2027-0001")
        self.assertTrue(self.history.matching_lines(line))

        decision = process_claim_line(line, self.history)

        self.assertEqual(decision.outcome, DENY)
        self.assertEqual(decision.reason, "This claim ID and line number was already processed")


if __name__ == "__main__":
    unittest.main()
