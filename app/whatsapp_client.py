"""WhatsApp Click-to-Chat URL generation and browser integration."""

from __future__ import annotations

from urllib.parse import quote
import webbrowser


class WhatsAppLaunchError(Exception):
    """Raised when a WhatsApp Click-to-Chat URL cannot be generated or opened."""


def build_whatsapp_url(phone_digits: str, message: str) -> str:
    """Build a WhatsApp Click-to-Chat URL with URL-encoded message text.

    Args:
        phone_digits: Digits-only phone number including country code.
        message: Personalized invitation text (Unicode supported).

    Returns:
        https://wa.me/PHONE_NUMBER?text=ENCODED_MESSAGE
    """
    cleaned_phone = "".join(ch for ch in str(phone_digits) if ch.isdigit())
    if not cleaned_phone:
        raise WhatsAppLaunchError("Cannot build WhatsApp URL: phone number is empty.")
    if not message or not message.strip():
        raise WhatsAppLaunchError("Cannot build WhatsApp URL: message text is empty.")

    encoded_message = quote(message, safe="")
    return f"https://wa.me/{cleaned_phone}?text={encoded_message}"


def open_whatsapp_chat(phone_digits: str, message: str) -> str:
    """Open the WhatsApp Click-to-Chat URL in the user's default browser.

    Returns the generated URL on success; raises WhatsAppLaunchError on failure.
    """
    url = build_whatsapp_url(phone_digits, message)
    try:
        opened = webbrowser.open(url, new=2)
    except Exception as exc:  # noqa: BLE001 - wrap OS/browser exceptions
        raise WhatsAppLaunchError(f"Failed to launch web browser: {exc}") from exc

    if not opened:
        raise WhatsAppLaunchError(
            "Web browser reported it could not open the WhatsApp Click-to-Chat URL. "
            "You can copy the URL and paste it directly into your browser."
        )
    return url
