"""Bilingual (Nepali and English) invitation message generator."""

from __future__ import annotations

from enum import Enum
from pathlib import Path

from app.models import ContactRecord, EventConfig


class LanguageMode(str, Enum):
    """Message rendering language options."""

    BILINGUAL = "Bilingual (Nepali + English)"
    NEPALI = "Nepali Only"
    ENGLISH = "English Only"


DEFAULT_NEPALI_TEMPLATE = """आदरणीय {recipient_name}ज्यू,{organization_nepali_line}
{sender_info} द्वारा {event_name} अन्तर्राष्ट्रिय सम्मेलन {event_date} मा {venue} मा आयोजना हुँदैछ।

सम्मेलनको मुख्य विषय (Theme): {theme}

लुम्बिनी प्रदेशलाई Research and Innovation Hub का रूपमा विकास गर्ने उद्देश्यसहित यस सम्मेलनमा उद्योग, शिक्षा तथा व्यवसाय क्षेत्रको सहकार्य र सहभागिताका लागि हार्दिक आमन्त्रण गर्दछौँ।
यहाँहरूले आर्थिक सहयोग, प्राविधिक योगदान, प्रविधि प्रदर्शनी, संयुक्त अनुसन्धान तथा दीर्घकालीन सहकार्यका विभिन्न क्षेत्रमा जोडिन सक्नुहुन्छ।

सहकार्य तथा सहभागितामा आफ्नो रुचि जनाउन कृपया यो फाराम भर्नुहोला:
🔗 {form_url}

यहाँको सक्रिय सहभागिता र सहकार्यको अपेक्षा गर्दछौँ।
{sender_info}"""

DEFAULT_ENGLISH_TEMPLATE = """Dear {recipient_name},{organization_english_line}
You are cordially invited to the {event_name}, organized by {sender_info}.

Theme: {theme}
Date: {event_date}
Venue: {venue}

With the objective of developing Lumbini Province as a Research and Innovation Hub, we warmly invite your collaboration and participation across sponsorship, technical contribution, technology exhibition, joint research, and long-term partnership.

Please express your interest by filling out the form below:
🔗 {form_url}

We look forward to your valuable participation and collaboration.
{sender_info}"""

DEFAULT_BILINGUAL_TEMPLATE = f"""{DEFAULT_NEPALI_TEMPLATE}

----------------------------------------

{DEFAULT_ENGLISH_TEMPLATE}"""


class TemplateError(Exception):
    """Raised when an invitation template cannot be read or saved."""


class _SafeDict(dict):
    """Dictionary returning the placeholder unchanged if an unknown key is present."""

    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


class MessageGenerator:
    """Loads templates and generates personalized bilingual invitations."""

    def __init__(self, template_path: Path | None = None) -> None:
        self.template_path = Path(template_path) if template_path else None

    def load_template(self) -> str:
        """Load the bilingual template from disk or return the built-in default."""
        if self.template_path and self.template_path.exists():
            try:
                content = self.template_path.read_text(encoding="utf-8").strip()
                if content:
                    return content
            except OSError as exc:
                raise TemplateError(
                    f"Unable to read invitation template '{self.template_path}': {exc}"
                ) from exc
        return DEFAULT_BILINGUAL_TEMPLATE

    def save_template(self, content: str) -> None:
        """Persist a custom bilingual template to disk."""
        if not self.template_path:
            raise TemplateError("No template path configured.")
        try:
            self.template_path.parent.mkdir(parents=True, exist_ok=True)
            self.template_path.write_text(content.strip() + "\n", encoding="utf-8")
        except OSError as exc:
            raise TemplateError(
                f"Unable to save invitation template '{self.template_path}': {exc}"
            ) from exc

    def build_context(
        self, contact: ContactRecord, config: EventConfig
    ) -> dict[str, str]:
        """Build placeholder mapping for a contact and event configuration."""
        recipient_name = contact.name.strip() or "Participant"
        org = contact.organization.strip()
        org_nepali = f"\nसंस्था: {org}" if org else ""
        org_english = f"\nOrganization: {org}" if org else ""
        return {
            "recipient_name": recipient_name,
            "name": recipient_name,
            "organization": org,
            "organization_nepali_line": org_nepali,
            "organization_english_line": org_english,
            "event_name": config.event_name.strip(),
            "event_date": config.event_date.strip(),
            "venue": config.venue.strip(),
            "theme": config.theme.strip(),
            "sender_info": config.sender_info.strip(),
            "form_url": config.form_url.strip(),
        }

    def generate(
        self,
        contact: ContactRecord,
        config: EventConfig,
        mode: LanguageMode = LanguageMode.BILINGUAL,
        template_override: str | None = None,
    ) -> str:
        """Render a personalized invitation for the selected language mode."""
        if template_override is not None:
            template_text = template_override
        elif mode == LanguageMode.NEPALI:
            template_text = self._extract_section(self.load_template(), index=0)
        elif mode == LanguageMode.ENGLISH:
            template_text = self._extract_section(self.load_template(), index=1)
        else:
            template_text = self.load_template()

        context = self.build_context(contact, config)
        return template_text.format_map(_SafeDict(context)).strip()

    @staticmethod
    def _extract_section(bilingual_text: str, index: int) -> str:
        """Split a bilingual template on the divider line when possible."""
        parts = [
            part.strip()
            for part in bilingual_text.split("----------------------------------------")
            if part.strip()
        ]
        if len(parts) >= 2:
            return parts[min(index, len(parts) - 1)]
        return DEFAULT_NEPALI_TEMPLATE if index == 0 else DEFAULT_ENGLISH_TEMPLATE
