"""CLM-204 acceptance tests: stop paying duplicate claim lines (spec.md section 4).

The PEND outcome does not exist yet, so these tests compare with the text "PEND" and do
not import it.
"""

import unittest
from datetime import date
from decimal import Decimal

from claims_intake.adjudication import process_claim_line
from claims_intake.models import DENY, PAY
from tests.helpers import make_line, make_screen, sample_history


class DuplicateClaimLineTests(unittest.TestCase):
    def setUp(self):
        self.history = sample_history()

    def test_at1_r1_exact_copy_of_paid_office_visit_is_denied(self):
        """AT-1, R1 (decision table row 1): an exact copy of a paid office visit is denied."""
        line = make_line(
            claim_id="CLM-2027-0101",
            member_id="M1001",
            billing_provider_npi="1900000011",
            date_of_service=date(2027, 1, 15),
            procedure_code="99213",
            units=1,
            charge_amount=Decimal("150.00"),
            place_of_service="11",
        )

        decision = process_claim_line(line, self.history)

        self.assertEqual(decision.outcome, DENY)
        self.assertEqual(
            decision.reason,
            "Exact duplicate claim/service (reason code 18) of paid claim CLM-2027-0001 line 1",
        )
        self.assertEqual(len(self.history.lines_for_member("M1001")), 4)

    def test_at2_r2_copy_with_different_units_is_pended(self):
        """AT-2, R2 (decision table row 3): a copy with different units is pended."""
        line = make_line(
            claim_id="CLM-2027-0105",
            member_id="M1002",
            billing_provider_npi="1900000033",
            date_of_service=date(2027, 1, 12),
            procedure_code="97110",
            units=3,
            charge_amount=Decimal("120.00"),
            place_of_service="11",
        )

        decision = process_claim_line(line, self.history)

        self.assertEqual(decision.outcome, "PEND")
        self.assertEqual(decision.reason, "Suspect duplicate of paid claim CLM-2027-0005 line 1")
        self.assertEqual(len(self.history.lines_for_member("M1002")), 4)

    def test_at3_r4_two_exact_matches_deny_names_the_lower_claim_id(self):
        """AT-3, R4 (decision table row 6): with two exact matches, the denial names the lower claim ID."""
        chest_xray = dict(
            member_id="M1001",
            billing_provider_npi="1900000022",
            date_of_service=date(2027, 1, 15),
            procedure_code="71046",
            units=1,
            charge_amount=Decimal("90.00"),
            place_of_service="22",
        )
        repeat_xray = make_line(claim_id="CLM-2027-0103", modifiers=("76",), **chest_xray)
        self.assertEqual(process_claim_line(repeat_xray, self.history).outcome, PAY)

        new_line = make_line(claim_id="CLM-2027-0111", modifiers=(), **chest_xray)
        decision = process_claim_line(new_line, self.history)

        self.assertEqual(decision.outcome, DENY)
        self.assertEqual(
            decision.reason,
            "Exact duplicate claim/service (reason code 18) of paid claim CLM-2027-0002 line 1",
        )

    def test_at4_r2_screen_shows_pended_line_and_its_reason(self):
        """AT-4, R2 (decision table row 2): the screen shows a pended line and its reason."""
        screen = make_screen(self.history)
        before = screen("GET", "/?claim=CLM-2027-0102&line=1")
        self.assertIn("4 paid lines", before)

        page = screen("POST", "/process", {"claim_id": "CLM-2027-0102", "line_number": "1"})

        self.assertIn('<span class="status pend">PEND</span>', page)
        self.assertIn("Suspect duplicate of paid claim CLM-2027-0001 line 1", page)
        self.assertIn("4 paid lines", page)


if __name__ == "__main__":
    unittest.main()
