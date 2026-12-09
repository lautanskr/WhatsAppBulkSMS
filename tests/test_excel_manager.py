"""Unit tests for Excel import, phone normalization, and consent validation."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

import openpyxl

from app.excel_manager import (
    ExcelImportError,
    create_sample_excel,
    import_contacts,
    normalize_phone,
    parse_consent,
)
from app.models import InvitationStatus


class TestPhoneNormalization(unittest.TestCase):
    """Verify phone number cleaning, Nepal 977 prefixing, and rejection rules."""

    def test_valid_10_digit_nepal_mobile(self) -> None:
        self.assertEqual(normalize_phone("9841234567"), (True, "9779841234567", ""))
        self.assertEqual(normalize_phone("974-123-4567"), (True, "9779741234567", ""))
        self.assertEqual(normalize_phone("9612345678"), (True, "9779612345678", ""))

    def test_valid_nepal_with_trunk_zero(self) -> None:
        self.assertEqual(normalize_phone("09841234567"), (True, "9779841234567", ""))

    def test_valid_nepal_with_country_code(self) -> None:
        self.assertEqual(normalize_phone("+977 984-1234567"), (True, "9779841234567", ""))
        self.assertEqual(normalize_phone("9779841234567"), (True, "9779841234567", ""))
        self.assertEqual(normalize_phone("009779841234567"), (True, "9779841234567", ""))

    def test_valid_international_numbers(self) -> None:
        self.assertEqual(normalize_phone("+1 (415) 555-0199"), (True, "14155550199", ""))
        self.assertEqual(normalize_phone("+91 98765 43210"), (True, "919876543210", ""))
        self.assertEqual(normalize_phone("+65 8123 4567"), (True, "6581234567", ""))

    def test_float_string_from_excel_numeric_cell(self) -> None:
        self.assertEqual(normalize_phone("9841234567.0"), (True, "9779841234567", ""))

    def test_invalid_numbers_rejected(self) -> None:
        for bad in ["", "   ", "abc", "12345", "984123456", "1234567890", "97798412", "0000000000"]:
            valid, digits, reason = normalize_phone(bad)
            self.assertFalse(valid, f"Expected '{bad}' to be rejected, got {digits}")
            self.assertEqual(digits, "")
            self.assertTrue(reason)


class TestConsentValidation(unittest.TestCase):
    """Verify FR-03 consent rules."""

    def test_consent_yes_only(self) -> None:
        self.assertTrue(parse_consent("Yes"))
        self.assertTrue(parse_consent(" yes "))
        self.assertTrue(parse_consent("YES"))
        self.assertFalse(parse_consent("No"))
        self.assertFalse(parse_consent(""))
        self.assertFalse(parse_consent(None))
        self.assertFalse(parse_consent("Maybe"))


class TestExcelImport(unittest.TestCase):
    """Verify .xlsx reading, schema checks, and contact validation."""

    def test_import_sample_excel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample_path = Path(tmp) / "sample.xlsx"
            create_sample_excel(sample_path)
            records = import_contacts(sample_path)

            self.assertEqual(len(records), 7)
            self.assertTrue(records[0].eligible)
            self.assertEqual(records[0].normalized_phone, "9779841234567")
            self.assertEqual(records[0].status, InvitationStatus.PENDING)

            # Nepali Unicode name preserved
            self.assertEqual(records[1].name, "प्रो. सीता अधिकारी")
            self.assertEqual(records[1].normalized_phone, "9779851122334")

            # Consent = No -> not eligible, Skipped
            no_consent = records[4]
            self.assertFalse(no_consent.has_consent)
            self.assertFalse(no_consent.eligible)
            self.assertEqual(no_consent.status, InvitationStatus.SKIPPED)

            # Missing name -> Invalid
            missing_name = records[5]
            self.assertFalse(missing_name.is_valid)
            self.assertEqual(missing_name.status, InvitationStatus.INVALID)

            # Invalid phone -> Invalid
            bad_phone = records[6]
            self.assertFalse(bad_phone.is_valid)
            self.assertEqual(bad_phone.status, InvitationStatus.INVALID)

    def test_missing_file_raises_error(self) -> None:
        with self.assertRaises(ExcelImportError):
            import_contacts(Path("non_existent_contacts_file.xlsx"))

    def test_unsupported_extension_raises_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_file = Path(tmp) / "contacts.txt"
            bad_file.write_text("name,phone,consent\nA,9841234567,Yes\n", encoding="utf-8")
            with self.assertRaises(ExcelImportError):
                import_contacts(bad_file)

    def test_missing_required_columns_raises_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "missing_cols.xlsx"
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.append(["name", "organization"])
            ws.append(["Alice", "LTU"])
            wb.save(path)

            with self.assertRaises(ExcelImportError) as ctx:
                import_contacts(path)
            self.assertIn("phone", str(ctx.exception).lower())
            self.assertIn("consent", str(ctx.exception).lower())

    def test_empty_workbook_raises_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty.xlsx"
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.append(["name", "phone", "consent"])
            wb.save(path)

            with self.assertRaises(ExcelImportError):
                import_contacts(path)


if __name__ == "__main__":
    unittest.main()
