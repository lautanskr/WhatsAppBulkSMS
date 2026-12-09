"""CSV invitation log persistence and campaign report export."""

from __future__ import annotations

import csv
from pathlib import Path

from app.models import ContactRecord, InvitationStatus, current_timestamp

LOG_FIELDNAMES = ["name", "phone", "organization", "status", "updated_at"]
REPORT_FIELDNAMES = [
    "name",
    "phone",
    "organization",
    "consent",
    "eligibility",
    "status",
    "validation_note",
    "updated_at",
]


class StatusPersistenceError(Exception):
    """Raised when reading/writing the CSV log or campaign report fails."""


class StatusManager:
    """Manages local CSV status history (data/sent_log.csv) and campaign reports."""

    def __init__(self, log_path: Path | str) -> None:
        self.log_path = Path(log_path)

    def load_log(self) -> dict[tuple[str, str], tuple[InvitationStatus, str]]:
        """Load saved statuses keyed by (normalized_phone, name_lower).

        Also stores fallback key (normalized_phone, "") for matching phone numbers
        when names differ slightly across imports.
        """
        if not self.log_path.exists():
            return {}

        history: dict[tuple[str, str], tuple[InvitationStatus, str]] = {}
        try:
            with self.log_path.open("r", encoding="utf-8-sig", newline="") as fh:
                reader = csv.DictReader(fh)
                for row in reader:
                    phone = (row.get("phone") or "").strip()
                    name = (row.get("name") or "").strip()
                    raw_status = (row.get("status") or "").strip()
                    updated_at = (row.get("updated_at") or "").strip()
                    try:
                        status = InvitationStatus(raw_status)
                    except ValueError:
                        continue
                    if phone:
                        history[(phone, name.lower())] = (status, updated_at)
                        history[(phone, "")] = (status, updated_at)
        except OSError as exc:
            raise StatusPersistenceError(
                f"Unable to read invitation log '{self.log_path}': {exc}"
            ) from exc

        return history

    def merge_saved_statuses(self, contacts: list[ContactRecord]) -> None:
        """Restore previously recorded statuses onto newly imported eligible contacts."""
        history = self.load_log()
        if not history:
            return

        for contact in contacts:
            if not contact.eligible:
                continue
            match = history.get((contact.normalized_phone, contact.name.lower()))
            if match is None:
                match = history.get((contact.normalized_phone, ""))
            if match is not None:
                saved_status, saved_time = match
                if saved_status in {
                    InvitationStatus.PENDING,
                    InvitationStatus.SENT,
                    InvitationStatus.SKIPPED,
                }:
                    contact.status = saved_status
                    if saved_time:
                        contact.updated_at = saved_time

    def save_log(self, contacts: list[ContactRecord]) -> None:
        """Persist current contact statuses to data/sent_log.csv."""
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("w", encoding="utf-8-sig", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=LOG_FIELDNAMES)
                writer.writeheader()
                for contact in contacts:
                    writer.writerow(
                        {
                            "name": contact.name,
                            "phone": contact.display_phone,
                            "organization": contact.organization,
                            "status": contact.status.value,
                            "updated_at": contact.updated_at,
                        }
                    )
        except OSError as exc:
            raise StatusPersistenceError(
                f"Unable to write invitation log '{self.log_path}': {exc}"
            ) from exc

    def update_status(
        self,
        contacts: list[ContactRecord],
        contact: ContactRecord,
        new_status: InvitationStatus,
    ) -> None:
        """Update a contact's invitation status, timestamp, and persist the log."""
        contact.status = new_status
        contact.updated_at = current_timestamp()
        self.save_log(contacts)

    def export_campaign_report(
        self, contacts: list[ContactRecord], report_path: Path | str
    ) -> Path:
        """Export full campaign report CSV including consent, eligibility, and status."""
        if not contacts:
            raise StatusPersistenceError("No contacts loaded to export.")

        destination = Path(report_path)
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("w", encoding="utf-8-sig", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=REPORT_FIELDNAMES)
                writer.writeheader()
                for contact in contacts:
                    writer.writerow(
                        {
                            "name": contact.name,
                            "phone": contact.display_phone,
                            "organization": contact.organization,
                            "consent": contact.consent_display,
                            "eligibility": contact.eligibility_display,
                            "status": contact.status.value,
                            "validation_note": contact.validation_note,
                            "updated_at": contact.updated_at,
                        }
                    )
        except OSError as exc:
            raise StatusPersistenceError(
                f"Unable to export campaign report to '{destination}': {exc}"
            ) from exc

        return destination
