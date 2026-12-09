"""Unit tests for bilingual Nepali & English message generation."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from app.message_generator import LanguageMode, MessageGenerator
from app.models import ContactRecord, EventConfig, InvitationStatus


class TestMessageGenerator(unittest.TestCase):
    """Verify personalized bilingual invitation rendering and template loading."""

    def setUp(self) -> None:
        self.contact = ContactRecord(
            row_index=2,
            name="डा. रमेश थापा",
            raw_phone="9841234567",
            normalized_phone="9779841234567",
            organization="Lumbini Tech Hub",
            consent_raw="Yes",
            has_consent=True,
            is_valid=True,
            eligible=True,
            status=InvitationStatus.PENDING,
        )
        self.config = EventConfig(
            event_name="IC-ECASA 2027",
            event_date="20–21 February 2027",
            venue="Lumbini Technological University, Nepalgunj, Nepal",
            theme="GeoAI & Smart Infrastructure",
            sender_info="Organizing Committee, LTU",
            form_url="https://forms.gle/RE64QgmGW4LBRNtt7",
        )

    def test_bilingual_message_contains_nepali_english_and_event_details(self) -> None:
        gen = MessageGenerator()
        msg = gen.generate(self.contact, self.config, mode=LanguageMode.BILINGUAL)

        self.assertIn("आदरणीय डा. रमेश थापाज्यू", msg)
        self.assertIn("Dear डा. रमेश थापा,", msg)
        self.assertIn("IC-ECASA 2027", msg)
        self.assertIn("20–21 February 2027", msg)
        self.assertIn("Lumbini Technological University, Nepalgunj, Nepal", msg)
        self.assertIn("GeoAI & Smart Infrastructure", msg)
        self.assertIn("Organizing Committee, LTU", msg)
        self.assertIn("Lumbini Tech Hub", msg)
        self.assertIn("https://forms.gle/RE64QgmGW4LBRNtt7", msg)

    def test_single_language_modes(self) -> None:
        gen = MessageGenerator()
        nepali = gen.generate(self.contact, self.config, mode=LanguageMode.NEPALI)
        english = gen.generate(self.contact, self.config, mode=LanguageMode.ENGLISH)

        self.assertIn("आदरणीय डा. रमेश थापाज्यू", nepali)
        self.assertNotIn("Dear ", nepali)

        self.assertIn("Dear डा. रमेश थापा,", english)
        self.assertNotIn("आदरणीय", english)

    def test_template_save_and_load_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tpl_path = Path(tmp) / "invitation.txt"
            gen = MessageGenerator(tpl_path)
            gen.save_template("नमस्ते {recipient_name}! Event: {event_name}")
            rendered = gen.generate(self.contact, self.config)
            self.assertEqual(rendered, "नमस्ते डा. रमेश थापा! Event: IC-ECASA 2027")


if __name__ == "__main__":
    unittest.main()
