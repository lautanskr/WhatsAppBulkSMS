
# Software Requirements Specification (SRS)
# IC-ECASA 2027 WhatsApp Invitation Manager

**Version:** 1.0  
**Project Type:** Python Desktop Application  
**Platform:** Windows 10/11  
**Language:** Python 3.12  
**Interface:** Tkinter  
**Database:** CSV / Excel  
**Messaging Platform:** WhatsApp Web  

---

## 1. Introduction

### 1.1 Purpose

The purpose of this project is to develop a Python-based desktop
application for managing event invitations for IC-ECASA 2027.

The application will allow organizers to import recipient details
from Excel, generate personalized bilingual invitations in Nepali
and English, open WhatsApp chats without saving phone numbers,
and maintain invitation activity records.

The application will simplify invitation management for campaigns
involving approximately 100–500 recipients.

### 1.2 Project Objectives

- Automate recipient data processing.
- Avoid manually saving hundreds of phone numbers.
- Generate personalized event invitations.
- Support Nepali and English languages.
- Open WhatsApp chats using Click-to-Chat links.
- Maintain invitation status records.
- Generate campaign reports.
- Reduce manual administrative workload.

### 1.3 Project Scope

The system will provide:

1. Excel contact import.
2. Contact validation.
3. Consent-based recipient filtering.
4. Bilingual message generation.
5. Message preview.
6. WhatsApp Web integration.
7. Manual invitation status tracking.
8. Campaign report generation.

The application will NOT automatically send messages or bypass
WhatsApp's messaging restrictions.

---

## 2. Event Information

### 2.1 Event Name

International Conference on Engineering, Computing and
Applied Sciences (IC-ECASA 2027).

### 2.2 Theme

GeoAI, Smart Infrastructure and Digital Innovation for
Climate-Resilient and Sustainable Development.

### 2.3 Event Details

- Date: 20–21 February 2027
- Venue: Lumbini Technological University, Nepalgunj, Nepal
- Organizer: Lumbini Technological University

Note: Event information must be configurable from the application.

---

## 3. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| GUI Framework | Tkinter |
| Excel Processing | Pandas |
| Excel Reader/Writer | OpenPyXL |
| URL Encoding | urllib.parse |
| Browser Integration | webbrowser |
| Activity Logging | CSV |
| Operating System | Windows 10/11 |

### 3.1 Python Dependencies

- pandas
- openpyxl

Tkinter is included with standard Windows Python installations.

---

## 4. System Architecture

The application will follow a modular desktop architecture.

### 4.1 Architecture Diagram

```text
+--------------------------+
|       User Interface     |
|         Tkinter          |
+------------+-------------+
             |
             v
+--------------------------+
|    Application Logic     |
+------------+-------------+
             |
    +--------+---------+
    |        |         |
    v        v         v
 Excel    Message    Status
 Manager  Generator  Manager
    |        |         |
    v        v         v
 Excel   Bilingual   CSV Log
 File    Templates
             |
             v
+--------------------------+
|   WhatsApp Click-to-Chat |
|        Integration       |
+------------+-------------+
             |
             v
+--------------------------+
|       WhatsApp Web       |
|     Manual Confirmation |
+--------------------------+
```

---

## 5. Functional Requirements

### FR-01: Excel Contact Import

The system shall allow users to upload an Excel workbook.

Supported file format:

- .xlsx
- .xls

Required columns:

- name
- phone
- consent

Optional columns:

- organization

### FR-02: Contact Validation

The system shall:

- Validate phone number formats.
- Remove spaces and non-numeric characters.
- Support international country codes.
- Automatically prefix Nepal's country code (977)
  for valid 10-digit Nepal mobile numbers.
- Reject invalid phone numbers.
- Exclude records with missing names.

### FR-03: Consent Management

The application shall only prepare invitations for contacts
whose consent field is set to Yes.

Contacts with No or blank consent shall not be eligible.

### FR-04: Bilingual Invitation Generator

The system shall generate personalized invitations in
English and Nepali.

The invitation shall contain:

- Recipient name.
- Event name.
- Conference theme.
- Event date.
- Venue.
- Organizing committee information.

### FR-05: Message Preview

The user shall be able to preview the generated invitation
before opening WhatsApp.

### FR-06: WhatsApp Integration

The system shall generate WhatsApp Click-to-Chat URLs.

URL format:

https://wa.me/PHONE_NUMBER?text=ENCODED_MESSAGE

Requirements:

- Phone numbers shall include the country code.
- Messages shall be URL encoded.
- The browser shall open the selected WhatsApp chat.
- The user shall manually review and send the message.
- The application shall not automatically send messages.

### FR-07: Invitation Status Management

The system shall support the following statuses:

| Status | Description |
|---|---|
| Pending | Not yet processed |
| Sent | Manually confirmed as sent |
| Skipped | Intentionally skipped |
| Invalid | Invalid recipient details |

The system shall record:

- Recipient name.
- Phone number.
- Organization.
- Invitation status.
- Updated timestamp.

A Sent status represents user confirmation, not verified
WhatsApp delivery.

### FR-08: Campaign Reporting

The application shall allow users to export campaign reports
in CSV format.

Reports shall include:

- Recipient information.
- Consent status.
- Eligibility.
- Invitation status.
- Updated timestamp.

---

## 6. Non-Functional Requirements

### NFR-01: Usability

The interface should be simple and understandable for
administrative users.

### NFR-02: Performance

The application should handle 100–500 contacts without
significant performance problems.

### NFR-03: Reliability

The application shall preserve invitation records locally.

### NFR-04: Data Privacy

- Contact information shall remain locally stored.
- No contact database shall be uploaded to an external server.
- Only opted-in recipients shall be eligible.
- Users shall be able to manage their local contact files.

### NFR-05: Compatibility

The application shall support Windows 10 and Windows 11.

### NFR-06: Localization

The system shall support Unicode text, including Devanagari
characters used in Nepali invitations.

---

## 7. User Interface Requirements

The desktop interface shall contain the following sections.

### 7.1 Event Configuration

Fields:

- Event Name
- Event Date
- Venue
- Conference Theme
- Sender Information

### 7.2 Contact Management

Features:

- Import Excel.
- Display recipient list.
- Display phone numbers.
- Display consent status.
- Display invitation status.

### 7.3 Message Preview

Features:

- Display personalized invitation.
- Support Nepali Unicode.
- Support English text.
- Preview before opening WhatsApp.

### 7.4 Action Controls

Buttons:

- Import Excel Contacts
- Download Sample Excel
- Open Selected WhatsApp Chat
- Mark as Sent
- Mark as Skipped
- Mark Pending
- Export Campaign Report

---

## 8. Data Design

### 8.1 Excel Contact Table

| Field | Type | Description |
|---|---|---|
| name | String | Recipient name |
| phone | String | International phone number |
| organization | String | Recipient organization |
| consent | String | Yes / No |

### 8.2 Invitation Log

File: data/sent_log.csv

| Field | Type |
|---|---|
| name | String |
| phone | String |
| organization | String |
| status | String |
| updated_at | DateTime |

---

## 9. Project Directory Structure

```text
IC_ECASA_WhatsApp_Manager/
│
├── main.py
├── requirements.txt
├── README.md
├── spec.md
│
├── data/
│   ├── contacts.xlsx
│   └── sent_log.csv
│
├── templates/
│   └── invitation.txt
│
└── reports/
    └── campaign_report.csv
```

---

## 10. Application Workflow

1. User launches the application.
2. User configures event information.
3. User imports the Excel contact list.
4. Application validates recipient information.
5. Application checks consent.
6. Application displays eligible recipients.
7. User selects a recipient.
8. Application generates a bilingual invitation.
9. User reviews the message.
10. Application opens the WhatsApp chat.
11. User manually presses Send in WhatsApp.
12. User returns to the application.
13. User confirms the invitation status.
14. Application updates the CSV log.
15. User exports the campaign report.

---

## 11. Error Handling

The system shall handle:

- Missing Excel files.
- Unsupported file formats.
- Missing required columns.
- Invalid phone numbers.
- Empty recipient names.
- Missing consent information.
- Browser launch failures.
- CSV file access errors.
- Empty contact lists.

The system shall display understandable error messages.

---

## 12. Testing Requirements

### 12.1 Unit Testing

Test individual functions:

- Phone number normalization.
- Excel file reading.
- Consent validation.
- Invitation generation.
- URL encoding.
- Status recording.
- Report export.

### 12.2 Integration Testing

Test:

- Excel import with GUI.
- Contact selection and message preview.
- WhatsApp URL generation.
- Browser integration.
- Status logging.

### 12.3 User Acceptance Testing

Test with 3–5 opted-in recipients before using the
complete contact list.

### 12.4 Acceptance Criteria

The project will be considered successful when:

- Excel contacts can be imported.
- Invalid numbers are identified.
- Non-consenting contacts are excluded.
- Personalized bilingual messages are generated.
- WhatsApp Web opens the correct chat.
- Messages remain unsent until manually confirmed.
- Invitation status is recorded correctly.
- Campaign reports can be exported.

---

## 13. Future Enhancements

Possible future versions may include:

- SQLite database integration.
- Search and filter contacts.
- Duplicate phone number detection.
- Multiple invitation templates.
- Campaign analytics dashboard.
- PDF campaign reports.
- Contact import from CSV.
- Official WhatsApp Business Platform integration.
- Delivery status tracking through authorized API webhooks.
- User authentication and role management.

---

## 14. Project Limitations

1. WhatsApp Web must be logged in.
2. Internet connectivity is required.
3. The application does not send messages automatically.
4. WhatsApp delivery status cannot be verified through
   Click-to-Chat.
5. The application does not bypass WhatsApp messaging limits.
6. Recipients must have opted in to receive invitations.

---

## 15. Conclusion

The IC-ECASA 2027 WhatsApp Invitation Manager will provide
a practical desktop-based solution for organizing and
managing event invitations.

By combining Python, Excel processing, Tkinter, and
WhatsApp Click-to-Chat, the application will reduce
repetitive administrative work while maintaining
recipient consent, manual sending control, and
campaign records.

The design will also provide a foundation for future
integration with the official WhatsApp Business Platform.
```

**Suggested project location:** `IC_ECASA_WhatsApp_Manager/spec.md`