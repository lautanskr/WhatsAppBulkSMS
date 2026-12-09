# IC-ECASA 2027 WhatsApp Invitation Manager

A Python 3.12 Tkinter desktop application for managing consent-based bilingual (Nepali and English) WhatsApp invitations for **IC-ECASA 2027** (*International Conference on Engineering, Computing and Applied Sciences*).

## Features

- **Configurable Event Details**: Edit Event Name, Date, Venue, Conference Theme, Sender Info, and Registration/Collaboration Form URL directly from the UI (`data/event_config.json`).
- **Excel Contact Import (`.xlsx`, `.xls`)**: Validates required columns (`name`, `phone`, `consent`) and optional `organization` column, with a built-in **Download Sample Excel** generator.
- **Phone Normalization & Validation**: Strips non-numeric characters, automatically prefixes Nepal's country code (`977`) for valid 10-digit Nepal mobile numbers, preserves international country codes, and flags invalid numbers or missing names.
- **Consent-Based Eligibility**: Only prepares invitations for contacts with `consent = Yes`. Contacts with `No` or blank consent are marked ineligible and excluded from WhatsApp chat launches.
- **Bilingual Nepali & English Preview**: Renders personalized Unicode Devanagari and English invitations from `templates/invitation.txt` with live editing and template customization.
- **WhatsApp Click-to-Chat Integration**: Generates `https://wa.me/PHONE?text=ENCODED_MESSAGE` URLs and opens WhatsApp Web in your default browser for manual review and sending.
- **Local Status Logging & CSV Campaign Reports**: Persists statuses (`Pending`, `Sent`, `Skipped`, `Invalid`) with timestamps in `data/sent_log.csv` and exports full campaign reports to `reports/campaign_report.csv`.

## Project Structure

```text
WhatsAppBulkSMS/
├── main.py                  # Application entry point
├── requirements.txt         # Python dependencies
├── README.md
├── spec.md                  # Software Requirements Specification
├── message.docx             # Original Nepali invitation reference
├── app/
│   ├── models.py            # Domain models & status enums
│   ├── config_manager.py    # Event configuration persistence
│   ├── excel_manager.py     # Excel import, phone validation, sample generator
│   ├── message_generator.py # Bilingual template rendering
│   ├── whatsapp_client.py   # Click-to-Chat URL builder & browser launcher
│   ├── status_manager.py    # CSV log & campaign report exporter
│   └── ui.py                # Tkinter desktop GUI
├── data/
│   ├── contacts.xlsx        # Sample Excel contact workbook
│   └── sent_log.csv         # Local status persistence log
├── templates/
│   └── invitation.txt       # Bilingual Nepali + English invitation template
├── reports/
│   └── .gitkeep             # Exported CSV campaign reports
└── tests/                   # Unit and integration tests
```

## Setup & Running

1. Install Python 3.12 (with Tkinter included on Windows).
2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Launch the application:

```powershell
python main.py
```

## Workflow

1. Review or update **Event Configuration** and click **Save Config & Refresh Preview**.
2. Click **Import Excel Contacts** (or **Download Sample Excel** to inspect the expected format; a sample workbook is also available at `data/contacts.xlsx`).
3. Select an eligible recipient from the table and review the personalized bilingual preview.
4. Click **Open Selected WhatsApp Chat** to open WhatsApp Web in your browser.
5. Manually review and send the message in WhatsApp Web, then return and click **Mark as Sent** (or **Mark as Skipped**).
6. Click **Export Campaign Report** to save a complete CSV report.

## Running Tests

```powershell
python -m unittest discover -s tests -v
```
