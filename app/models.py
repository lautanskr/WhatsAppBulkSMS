"""Core domain models and constants for the WhatsApp Invitation Manager."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class InvitationStatus(str, Enum):
    """Supported invitation processing statuses (FR-07)."""

    PENDING = "Pending"
    SENT = "Sent"
    SKIPPED = "Skipped"
    INVALID = "Invalid"


DEFAULT_EVENT_NAME = (
    "International Conference on Engineering, Computing and Applied Sciences "
    "(IC-ECASA 2027)"
)
DEFAULT_EVENT_DATE = "20–21 February 2027"
DEFAULT_VENUE = "Lumbini Technological University, Nepalgunj, Nepal"
DEFAULT_THEME = (
    "GeoAI, Smart Infrastructure and Digital Innovation for "
    "Climate-Resilient and Sustainable Development."
)
DEFAULT_SENDER_INFO = (
    "Organizing Committee, IC-ECASA 2027 | "
    "Lumbini Technological University (LTU), Nepalgunj"
)
DEFAULT_FORM_URL = "https://forms.gle/RE64QgmGW4LBRNtt7"


@dataclass
class EventConfig:
    """Configurable event details used when rendering invitations."""

    event_name: str = DEFAULT_EVENT_NAME
    event_date: str = DEFAULT_EVENT_DATE
    venue: str = DEFAULT_VENUE
    theme: str = DEFAULT_THEME
    sender_info: str = DEFAULT_SENDER_INFO
    form_url: str = DEFAULT_FORM_URL

    def to_dict(self) -> dict[str, str]:
        """Serialize configuration to a plain dictionary."""
        return {
            "event_name": self.event_name,
            "event_date": self.event_date,
            "venue": self.venue,
            "theme": self.theme,
            "sender_info": self.sender_info,
            "form_url": self.form_url,
        }

    @classmethod
    def from_dict(cls, data: dict[str, str] | None) -> EventConfig:
        """Create an EventConfig from a dictionary, falling back to defaults."""
        if not data:
            return cls()
        defaults = cls()
        return cls(
            event_name=str(data.get("event_name") or defaults.event_name),
            event_date=str(data.get("event_date") or defaults.event_date),
            venue=str(data.get("venue") or defaults.venue),
            theme=str(data.get("theme") or defaults.theme),
            sender_info=str(data.get("sender_info") or defaults.sender_info),
            form_url=str(data.get("form_url") or defaults.form_url),
        )


@dataclass
class ContactRecord:
    """Validated recipient record tracked throughout an invitation campaign."""

    row_index: int
    name: str
    raw_phone: str
    normalized_phone: str
    organization: str
    consent_raw: str
    has_consent: bool
    is_valid: bool
    eligible: bool
    status: InvitationStatus = InvitationStatus.PENDING
    validation_note: str = ""
    updated_at: str = field(default_factory=lambda: current_timestamp())

    @property
    def consent_display(self) -> str:
        """Return human-readable consent value for UI and CSV reports."""
        if self.has_consent:
            return "Yes"
        cleaned = self.consent_raw.strip()
        return cleaned if cleaned else "Blank"

    @property
    def eligibility_display(self) -> str:
        """Return eligibility label for UI and CSV reports."""
        return "Eligible" if self.eligible else "Not Eligible"

    @property
    def display_phone(self) -> str:
        """Return normalized phone when valid, otherwise the raw input."""
        return self.normalized_phone if self.normalized_phone else self.raw_phone


def current_timestamp() -> str:
    """Return an ISO-like local timestamp string."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
