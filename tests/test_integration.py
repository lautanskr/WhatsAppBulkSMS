"""Integration tests covering GUI workflow from Excel import to CSV report export."""

from __future__ import annotations

import csv
from pathlib import Path
import tempfile
import time
import tkinter as tk
import unittest

import openpyxl

from app.excel_manager import create_sample_excel
from app.models import InvitationStatus
from app.ui import InvitationManagerApp


class TestGuiWorkflowIntegration(unittest.TestCase):
    """End-to-end integration test against the Tkinter InvitationManagerApp."""

    def test_import_preview_whatsapp_launch_and_manual_confirmation(self) -> None:
        opened_calls: list[tuple[str, str]] = []

        def fake_open_chat(phone: str, message: str) -> str:
            opened_calls.append((phone, message))
            return f"https://wa.me/{phone}?text=mocked"

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            excel_path = base / "contacts.xlsx"
            create_sample_excel(excel_path)

            root = tk.Tk()
            root.withdraw()
            try:
                app = InvitationManagerApp(
                    root=root,
                    base_dir=base,
                    open_chat_fn=fake_open_chat,
                )

                # Configure event and save
                app.var_event_name.set("IC-ECASA 2027 Custom")
                app.on_save_config()
                self.assertTrue((base / "data" / "event_config.json").exists())

                # Import Excel
                loaded = app.load_contacts_from_path(excel_path)
                self.assertTrue(loaded)
                self.assertEqual(len(app.contacts), 7)

                # First contact is eligible and selected automatically
                self.assertIsNotNone(app.selected_contact)
                assert app.selected_contact is not None
                first_contact = app.selected_contact
                self.assertEqual(first_contact.name, "Dr. Aarav Sharma")
                self.assertEqual(first_contact.status, InvitationStatus.PENDING)

                # Message preview contains Nepali & English text + updated event name
                preview = app._get_preview_message()
                self.assertIn("IC-ECASA 2027 Custom", preview)
                self.assertIn("आदरणीय Dr. Aarav Sharmaज्यू", preview)
                self.assertIn("Dear Dr. Aarav Sharma,", preview)
                self.assertTrue(
                    app.var_wa_url.get().startswith("https://wa.me/9779841234567?text=")
                )

                # Opening WhatsApp chat invokes launcher but keeps status Pending (FR-06/12.4)
                app.on_open_whatsapp()
                self.assertEqual(len(opened_calls), 1)
                self.assertEqual(opened_calls[0][0], "9779841234567")
                self.assertEqual(first_contact.status, InvitationStatus.PENDING)

                # Manually confirm Sent
                app.on_set_status(InvitationStatus.SENT)
                self.assertEqual(first_contact.status, InvitationStatus.SENT)

                # Verify sent_log.csv persisted
                log_path = base / "data" / "sent_log.csv"
                self.assertTrue(log_path.exists())

                # Export campaign report directly via status_manager
                report_path = base / "reports" / "campaign_report.csv"
                app.status_manager.export_campaign_report(app.contacts, report_path)
                with report_path.open("r", encoding="utf-8-sig", newline="") as fh:
                    rows = list(csv.DictReader(fh))
                self.assertEqual(len(rows), 7)
                self.assertEqual(rows[0]["status"], "Sent")
            finally:
                root.destroy()

    def test_handles_500_contacts_efficiently(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            excel_path = base / "bulk_500.xlsx"
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.append(["name", "phone", "organization", "consent"])
            for i in range(500):
                ws.append([f"Recipient {i}", f"984100{i:04d}", f"Org {i % 10}", "Yes"])
            wb.save(excel_path)

            root = tk.Tk()
            root.withdraw()
            try:
                app = InvitationManagerApp(root=root, base_dir=base)
                start = time.perf_counter()
                loaded = app.load_contacts_from_path(excel_path)
                elapsed = time.perf_counter() - start

                self.assertTrue(loaded)
                self.assertEqual(len(app.contacts), 500)
                self.assertLess(elapsed, 5.0)
            finally:
                root.destroy()


if __name__ == "__main__":
    unittest.main()
