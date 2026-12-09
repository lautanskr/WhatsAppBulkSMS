"""Unit tests for WhatsApp Click-to-Chat URL generation and browser integration."""

from __future__ import annotations

import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from app.whatsapp_client import (
    WhatsAppLaunchError,
    build_whatsapp_url,
    open_whatsapp_chat,
)


class TestWhatsAppClient(unittest.TestCase):
    """Verify URL encoding and webbrowser error handling."""

    def test_build_whatsapp_url_with_unicode_nepali(self) -> None:
        message = "नमस्ते Aarav!\nJoin IC-ECASA 2027 & collaborate."
        url = build_whatsapp_url("9779841234567", message)

        parsed = urlparse(url)
        self.assertEqual(parsed.scheme, "https")
        self.assertEqual(parsed.netloc, "wa.me")
        self.assertEqual(parsed.path, "/9779841234567")
        qs = parse_qs(parsed.query)
        self.assertEqual(qs["text"][0], message)

    def test_build_whatsapp_url_rejects_empty_inputs(self) -> None:
        with self.assertRaises(WhatsAppLaunchError):
            build_whatsapp_url("", "Hello")
        with self.assertRaises(WhatsAppLaunchError):
            build_whatsapp_url("9779841234567", "   ")

    def test_open_whatsapp_chat_invokes_browser(self) -> None:
        with patch("app.whatsapp_client.webbrowser.open", return_value=True) as mock_open:
            url = open_whatsapp_chat("9779841234567", "Hello IC-ECASA")
            self.assertTrue(url.startswith("https://wa.me/9779841234567?text="))
            mock_open.assert_called_once_with(url, new=2)

    def test_open_whatsapp_chat_raises_on_browser_failure(self) -> None:
        with patch("app.whatsapp_client.webbrowser.open", return_value=False):
            with self.assertRaises(WhatsAppLaunchError):
                open_whatsapp_chat("9779841234567", "Hello")


if __name__ == "__main__":
    unittest.main()
