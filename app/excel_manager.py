"""Excel contact import, phone normalization, consent filtering, and sample export."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import openpyxl
import pandas as pd

from app.models import ContactRecord, InvitationStatus, current_timestamp

SUPPORTED_EXTENSIONS = {".xlsx", ".xls"}
REQUIRED_COLUMNS = ("name", "phone", "consent")
OPTIONAL_COLUMNS = ("organization",)


class ExcelImportError(Exception):
    """Raised when an Excel file cannot be loaded or fails schema checks."""


def _clean_cell(value: Any) -> str:
    """Convert a cell value to a stripped string without 'nan'/'None' artifacts."""
    if value is None:
        return ""
    if isinstance(value, float) and pd.isna(value):
        return ""
    text = str(value).strip()
    if text.lower() in {"nan", "none", "nat"}:
        return ""
    return text


def _strip_numeric_float_suffix(raw: str) -> str:
    """Remove trailing '.0' added when numeric Excel cells are cast to str."""
    if re.fullmatch(r"\+?\d+\.0+", raw):
        return raw.split(".", 1)[0]
    return raw


def normalize_phone(raw_phone: Any) -> tuple[bool, str, str]:
    """Validate and normalize a phone number for WhatsApp Click-to-Chat.

    Rules (FR-02):
    - Remove spaces and non-numeric characters.
    - Prefix Nepal's country code (977) for valid 10-digit Nepal mobile numbers
      (starting with 96, 97, or 98), or 11-digit local 096/097/098 numbers.
    - Preserve valid international numbers with country codes (8-15 digits
      with explicit '+' / '00' prefix, or 11-15 digits without prefix).
    - Reject invalid lengths, missing country codes, or empty values.

    Returns:
        Tuple of (is_valid, normalized_digits, error_reason).
    """
    text = _clean_cell(raw_phone)
    if not text:
        return False, "", "Missing phone number"

    text = _strip_numeric_float_suffix(text)
    has_plus_prefix = text.startswith("+")
    has_double_zero_prefix = text.startswith("00")

    digits = re.sub(r"\D", "", text)
    if not digits:
        return False, "", "Phone number contains no digits"

    has_explicit_intl = has_plus_prefix
    if has_double_zero_prefix and len(digits) > 10 and not has_plus_prefix:
        digits = digits[2:]
        has_explicit_intl = True

    # Local 10-digit Nepal mobile (98..., 97..., 96...) without country code
    if not has_explicit_intl and len(digits) == 10 and digits[:2] in {"98", "97", "96"}:
        return True, f"977{digits}", ""

    # Local 11-digit Nepal mobile written with leading trunk zero (098...)
    if (
        not has_explicit_intl
        and len(digits) == 11
        and digits.startswith("0")
        and digits[1:3] in {"98", "97", "96"}
    ):
        return True, f"977{digits[1:]}", ""

    # Country codes in E.164 never start with 0
    if digits.startswith("0"):
        return False, "", "Invalid phone number: unexpected leading zero"

    # Reject all-zero or obviously bogus repeated single-digit placeholders
    if len(set(digits)) == 1:
        return False, "", "Invalid phone number"

    # Nepal numbers that already include 977
    if digits.startswith("977"):
        subscriber = digits[3:]
        if subscriber[:2] in {"98", "97", "96"} and len(subscriber) != 10:
            return (
                False,
                "",
                "Invalid Nepal mobile number length (expected 10 digits after 977)",
            )
        if not (11 <= len(digits) <= 13):
            return False, "", "Invalid Nepal phone number length"
        return True, digits, ""

    # General international E.164 validation
    if len(digits) > 15:
        return False, "", "Phone number exceeds maximum 15 digits"

    if has_explicit_intl:
        if len(digits) < 8:
            return False, "", "International phone number is too short"
        return True, digits, ""

    # Without explicit '+' or '00', require 11-15 digits (country code + number)
    if len(digits) < 11:
        return False, "", "Missing country code or invalid 10-digit number"

    return True, digits, ""


def parse_consent(raw_consent: Any) -> bool:
    """Return True only when consent is explicitly 'Yes' (case-insensitive)."""
    return _clean_cell(raw_consent).lower() == "yes"


def import_contacts(file_path: Path | str) -> list[ContactRecord]:
    """Read and validate contacts from an .xlsx or .xls workbook."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise ExcelImportError(f"Excel file not found: {path}")

    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ExcelImportError(
            f"Unsupported file format '{ext}'. Supported formats: .xlsx, .xls"
        )

    engine = "openpyxl" if ext == ".xlsx" else "xlrd"
    try:
        df = pd.read_excel(path, dtype=str, keep_default_na=False, engine=engine)
    except Exception as exc:  # noqa: BLE001 - wrap pandas/openpyxl/xlrd failures cleanly
        raise ExcelImportError(f"Failed to read Excel file '{path.name}': {exc}") from exc

    normalized_cols: dict[str, str] = {}
    for col in df.columns:
        key = str(col).strip().lower()
        if key and key not in normalized_cols:
            normalized_cols[key] = col

    missing = [col for col in REQUIRED_COLUMNS if col not in normalized_cols]
    if missing:
        raise ExcelImportError(
            f"Missing required column(s): {', '.join(missing)}. "
            f"Expected columns: {', '.join(REQUIRED_COLUMNS)} (optional: organization)."
        )

    name_col = normalized_cols["name"]
    phone_col = normalized_cols["phone"]
    consent_col = normalized_cols["consent"]
    org_col = normalized_cols.get("organization")

    records: list[ContactRecord] = []
    timestamp = current_timestamp()

    for idx, row in df.iterrows():
        name = _clean_cell(row[name_col])
        raw_phone = _clean_cell(row[phone_col])
        consent_raw = _clean_cell(row[consent_col])
        organization = _clean_cell(row[org_col]) if org_col is not None else ""

        # Skip completely blank trailing rows in Excel sheets
        if not any((name, raw_phone, consent_raw, organization)):
            continue

        row_number = int(idx) + 2  # Excel row number (1-indexed + header row)
        has_consent = parse_consent(consent_raw)

        if not name:
            records.append(
                ContactRecord(
                    row_index=row_number,
                    name="",
                    raw_phone=raw_phone,
                    normalized_phone="",
                    organization=organization,
                    consent_raw=consent_raw,
                    has_consent=has_consent,
                    is_valid=False,
                    eligible=False,
                    status=InvitationStatus.INVALID,
                    validation_note="Missing recipient name",
                    updated_at=timestamp,
                )
            )
            continue

        phone_valid, normalized_phone, phone_error = normalize_phone(raw_phone)
        if not phone_valid:
            records.append(
                ContactRecord(
                    row_index=row_number,
                    name=name,
                    raw_phone=raw_phone,
                    normalized_phone="",
                    organization=organization,
                    consent_raw=consent_raw,
                    has_consent=has_consent,
                    is_valid=False,
                    eligible=False,
                    status=InvitationStatus.INVALID,
                    validation_note=phone_error,
                    updated_at=timestamp,
                )
            )
            continue

        if not has_consent:
            records.append(
                ContactRecord(
                    row_index=row_number,
                    name=name,
                    raw_phone=raw_phone,
                    normalized_phone=normalized_phone,
                    organization=organization,
                    consent_raw=consent_raw,
                    has_consent=False,
                    is_valid=True,
                    eligible=False,
                    status=InvitationStatus.SKIPPED,
                    validation_note="Consent not granted (Yes required)",
                    updated_at=timestamp,
                )
            )
            continue

        records.append(
            ContactRecord(
                row_index=row_number,
                name=name,
                raw_phone=raw_phone,
                normalized_phone=normalized_phone,
                organization=organization,
                consent_raw=consent_raw,
                has_consent=True,
                is_valid=True,
                eligible=True,
                status=InvitationStatus.PENDING,
                validation_note="",
                updated_at=timestamp,
            )
        )

    if not records:
        raise ExcelImportError("The Excel workbook contains no contact rows.")

    return records


def create_sample_excel(output_path: Path | str) -> Path:
    """Create a sample contacts .xlsx workbook with text-formatted phone cells."""
    path = Path(output_path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Contacts"

        headers = ["name", "phone", "organization", "consent"]
        ws.append(headers)

        sample_rows = [
            ["Dr. Aarav Sharma", "9841234567", "Lumbini Technological University", "Yes"],
            ["प्रो. सीता अधिकारी", "+977 9851122334", "Nepalgunj Chamber of Commerce", "Yes"],
            ["Eng. Ramesh Thapa", "9741234567", "Mid-West Engineering Consultants", "Yes"],
            ["Dr. Priya Verma", "+91 98765 43210", "IIT Roorkee", "Yes"],
            ["Bikash Gurung", "9801234567", "Bheri Tech Hub", "No"],
            ["", "9812345678", "Example Missing Name", "Yes"],
            ["Invalid Phone Demo", "12345", "Demo Org", "Yes"],
        ]

        for row in sample_rows:
            ws.append(row)

        # Format phone column as text so Excel preserves leading zeros / '+' signs
        for row_idx in range(2, len(sample_rows) + 2):
            cell = ws.cell(row=row_idx, column=2)
            cell.number_format = "@"

        ws.column_dimensions["A"].width = 24
        ws.column_dimensions["B"].width = 20
        ws.column_dimensions["C"].width = 34
        ws.column_dimensions["D"].width = 12

        wb.save(path)
    except OSError as exc:
        raise ExcelImportError(f"Unable to save sample Excel file '{path}': {exc}") from exc

    return path
