"""Unit tests for CSV status persistence and campaign report export."""

from __future__ import annotations

import csv
from pathlib import Path
import tempfile
import unittest

from app.models import ContactRecord, InvitationStatus
from app.status_manager import StatusManager, StatusPersistenceError


class TestStatusManager(unittest.TestCase):
    """Verify sent_log.csv persistence and campaign_report.csv export."""

    def _sample_contacts(self) -> list[ContactRecord]:
        return [
            ContactRecord(
                row_index=2,
                name="सीता अधिकारी",
                raw_phone="9841234567",
                normalized_phone="9779841234567",
                organization="LTU",
                consent_raw="Yes",
                has_consent=True,
                is_valid=True,
                eligible=True,
                status=InvitationStatus.PENDING,
            ),
            ContactRecord(
                row_index=3,
                name="Bikash Gurung",
                raw_phone="9801234567",
                normalized_phone="9779801234567",
                organization="Bheri Hub",
                consent_raw="No",
                has_consent=False,
                is_valid=True,
                eligible=False,
                status=InvitationStatus.SKIPPED,
                validation_note="Consent not granted (Yes required)",
            ),
        ]

    def test_update_and_merge_saved_statuses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "sent_log.csv"
            manager = StatusManager(log_path)
            contacts = self._sample_contacts()

            manager.update_status(contacts, contacts[0], InvitationStatus.SENT)
            self.assertTrue(log_path.exists())

            # Re-importing fresh contacts restores the previously saved Sent status
            fresh_contacts = self._sample_contacts()
            manager.merge_saved_statuses(fresh_contacts)
            self.assertEqual(fresh_contacts[0].status, InvitationStatus.SENT)
            self.assertEqual(fresh_contacts[1].status, InvitationStatus.SKIPPED)

    def test_export_campaign_report_includes_all_required_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "sent_log.csv"
            report_path = Path(tmp) / "campaign_report.csv"
            manager = StatusManager(log_path)
            contacts = self._sample_contacts()
            manager.update_status(contacts, contacts[0], InvitationStatus.SENT)

            exported = manager.export_campaign_report(contacts, report_path)
            self.assertEqual(exported, report_path)

            with report_path.open("r", encoding="utf-8-sig", newline="") as fh:
                rows = list(csv.DictReader(fh))

            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["name"], "सीता अधिकारी")
            self.assertEqual(rows[0]["consent"], "Yes")
            self.assertEqual(rows[0]["eligibility"], "Eligible")
            self.assertEqual(rows[0]["status"], "Sent")
            self.assertTrue(rows[0]["updated_at"])

            self.assertEqual(rows[1]["consent"], "No")
            self.assertEqual(rows[1]["eligibility"], "Not Eligible")
            self.assertEqual(rows[1]["status"], "Skipped")

    def test_export_empty_contacts_raises_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            manager = StatusManager(Path(tmp) / "sent_log.csv")
            with self.assertRaises(StatusPersistenceError):
                manager.export_campaign_report([], Path(tmp) / "report.csv")


if __name__ == "__main__":
    unittest.main()
