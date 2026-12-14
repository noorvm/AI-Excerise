# 🤖 AI-Excerise: Gemini Python Tutor CLI & WhatsApp Booking Assistant

A collection of Python-based AI applications built with Google's Gemini API. This repository currently contains:

1. **Gemini Python Tutor CLI** – an interactive command-line tutor for learning Python.
2. **WhatsApp Booking Assistant** – a WhatsApp bot that captures booking confirmations from a configured group and answers authorized users' booking and availability enquiries.

---

## 📌 Projects Overview

### 1. Gemini Python Tutor CLI

A terminal-based Python learning assistant built with Python and the Google GenAI SDK (`google-genai`).

**Features**
- Ask Python programming questions directly from the terminal.
- Receive beginner-friendly explanations and examples.
- Continue multi-turn conversations with chat context.
- View previous messages using `history`.
- Start a fresh conversation using `reset`.
- Use terminal commands such as `help`, `clear`, and `exit`.
- Load the Gemini API key from environment variables using `python-dotenv`.

The tutor uses Gemini's chat interface and custom system instructions to keep responses focused on Python programming.

**Run**
```bash
pip install google-genai python-dotenv
```

Create a `.env` file in the repository root:
```env
GEMINI_API_KEY=your_gemini_api_key
```

Run the tutor:
```bash
python day2.py
```

---

### 2. WhatsApp Booking Assistant

A Python WhatsApp automation bot built with **Neonize**, **Google Gemini**, and **SQLite**. It helps track property bookings shared in a configured WhatsApp group and respond to booking-related direct messages from authorized users.

#### Feature Overview

- **WhatsApp event listener:** Connects to WhatsApp using Neonize and listens for incoming messages.
- **Booking confirmation detection:** Monitors a configured WhatsApp group and checks messages against a booking-confirmation format.
- **Booking information extraction:** Extracts the guest name, property name, check-in date, check-out date, total amount, advance amount, and balance from matching booking messages.
- **SQLite booking storage:** Saves parsed booking records in a local SQLite database, including the original message and booking status.
- **AI-assisted enquiry parsing:** Uses Gemini (`gemini-2.5-flash`) with a Pydantic response schema to identify the enquiry intent, property, and requested date range.
- **Availability checking:** Checks date overlaps against confirmed bookings using SQL queries and returns whether a property is free or booked.
- **Booking lookup:** Supports listing confirmed bookings for a requested date range.
- **Authorized direct-message replies:** Responds only to direct messages from JIDs configured in the allowlist.
- **Session persistence:** Neonize stores the WhatsApp login session locally so the bot can reconnect without scanning the QR code every time.

#### Example Enquiries

The bot is designed to handle enquiries such as:
- `Is Ay'sh Hut free from Dec 23 to Dec 25?`
- `Which rooms are free next weekend?`
- `Show all bookings in December`

The bot returns availability based on the booking records stored in its SQLite database. The configured property list in `ALL_PROPERTIES` determines which properties are included in an all-property availability response.

#### WhatsApp Bot Setup

**Requirements**
- Python 3.10+ (use a Python version supported by the installed Neonize package).
- A Gemini API key.
- WhatsApp account for pairing the bot.
- Access to the WhatsApp group whose booking confirmations should be monitored.

Install the dependencies used by the bot:
```bash
pip install neonize google-genai pydantic python-dateutil
```

Set the Gemini API key as an environment variable.

Windows PowerShell:
```powershell
$env:GEMINI_API_KEY="your_gemini_api_key"
```

Linux / WSL:
```bash
export GEMINI_API_KEY="your_gemini_api_key"
```

Before running, open `whatsapp-Bot/bot.py` and configure:
- `TARGET_GROUP_JID` with the WhatsApp group JID to monitor.
- `ALLOWED_USERS` with the WhatsApp JIDs allowed to send booking enquiries.
- `ALL_PROPERTIES` with the exact property or room names used by your bookings.

Run the bot from the repository root:
```bash
python whatsapp-Bot/bot.py
```

On first connection, follow the QR/pairing instructions shown by Neonize. Keep the generated WhatsApp session file private.

> **Note:** The bot currently expects booking confirmations to follow the message structure defined by `BOOKING_PATTERN` in `bot.py`. If the booking-message template changes, update the regular expression and test the parser. The booking database (`bookings.db`) is created locally when the bot starts.

---

## 🧰 Technologies Used

| Area | Technologies |
|---|---|
| Programming language | Python |
| Generative AI | Google Gemini API, Google GenAI SDK |
| CLI tutor | Gemini Chat API, system instructions |
| WhatsApp integration | Neonize |
| Structured AI extraction | Pydantic |
| Database | SQLite |
| Environment configuration | Environment variables, python-dotenv |
| Date parsing | python-dateutil |

---

## 🔐 Security Notes

- Never commit your Gemini API key, `.env` file, WhatsApp session files, or local databases containing booking/customer information.
- Keep WhatsApp group identifiers and authorized-user identifiers private where possible.
- The current bot configuration contains group and user identifiers in `bot.py`; replace these with your own values and consider moving them to environment variables before publishing.
- Add local runtime files such as `.env`, WhatsApp session databases, and booking databases to `.gitignore`.
- Do not share a live WhatsApp session database. Anyone with access to a valid session may be able to use that authenticated session.

---

## 🧠 Concepts Practiced

- Integrating applications with the Google Gemini API.
- Building stateful, multi-turn AI conversations.
- Using system instructions to guide model behaviour.
- Extracting structured data from natural-language messages.
- Validating model output with Pydantic.
- Combining AI-based interpretation with deterministic SQL checks.
- Listening to WhatsApp events and handling incoming messages.
- Parsing semi-structured text with regular expressions.
- Persisting records with SQLite.
- Managing environment variables and handling exceptions.

---

## 👨‍💻 Author

**Noor Mohammed**

GitHub: [@noorvm](https://github.com/noorvm)

---

## 📄 License

Created for learning and demonstration purposes.
