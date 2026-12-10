import os
import re
import json
import sqlite3
from datetime import datetime, date
from dateutil import parser as date_parser
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from neonize.client import NewClient
from neonize.events import ConnectedEv, MessageEv
from neonize.utils.message import extract_text

# ================= CONFIGURATION =================
TARGET_GROUP_JID = "120363000000000000@g.us"  # Replace with your booking group JID
ALLOWED_USERS = {
    "918137911153@s.whatsapp.net",  # Add authorized personal numbers (country code + number)
    "919447722907@s.whatsapp.net",
}
# List your exact property/room names so availability checks show which ones are free
ALL_PROPERTIES = [
    "Ay'sh Hut",
    # Add your other villa/room names here, e.g. "Ay'sh Villa", "Ay'sh Cottage"
]
DB_PATH = "bookings.db"
# =================================================

gemini_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])


# 1. DATABASE SETUP
def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guest_name TEXT NOT NULL,
                property_name TEXT NOT NULL,
                check_in TEXT NOT NULL,
                check_out TEXT NOT NULL,
                total_amount INTEGER DEFAULT 0,
                advance_amount INTEGER DEFAULT 0,
                balance_amount INTEGER DEFAULT 0,
                status TEXT DEFAULT 'CONFIRMED',
                raw_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(guest_name, property_name, check_in, check_out)
            )
        """)


def normalize_property_name(raw_name: str) -> str:
    """Strips '@ awwa beach' suffix so property names stay clean and consistent."""
    cleaned = re.sub(r"\s*@\s*awwa\s*beach.*$", "", raw_name, flags=re.IGNORECASE).strip()
    return cleaned


# 2. REGEX PARSER FOR YOUR BOOKING TEMPLATE
BOOKING_PATTERN = re.compile(
    r"Hey\s+(?P<guest>.+?)\s*!\s*Thank you for booking with us at\s+(?P<property>.+?)\."
    r".*?Check-in\s+(?P<checkin>\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]+\s+\d{4})"
    r".*?Check-out\s+(?P<checkout>\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]+\s+\d{4})"
    r"(?:.*?Total amount\s*₹\s*(?P<total>\d+))?"
    r"(?:.*?Advance\s*₹\s*(?P<advance>\d+))?"
    r"(?:.*?Balance\s*₹\s*(?P<balance>\d+))?",
    re.IGNORECASE | re.DOTALL,
)


def parse_and_store_booking(text: str) -> bool:
    match = BOOKING_PATTERN.search(text)
    if not match:
        return False

    guest_name = match.group("guest").strip()
    property_name = normalize_property_name(match.group("property"))
    check_in_iso = date_parser.parse(match.group("checkin")).strftime("%Y-%m-%d")
    check_out_iso = date_parser.parse(match.group("checkout")).strftime("%Y-%m-%d")
    total = int(match.group("total") or 0)
    advance = int(match.group("advance") or 0)
    balance = int(match.group("balance") or 0)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO bookings
            (guest_name, property_name, check_in, check_out, total_amount, advance_amount, balance_amount, status, raw_message)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'CONFIRMED', ?)
            """,
            (guest_name, property_name, check_in_iso, check_out_iso, total, advance, balance, text),
        )
    print(f"[SAVED] {property_name} | {guest_name} | {check_in_iso} -> {check_out_iso}")
    return True


# 3. GEMINI QUERY EXTRACTION + DETERMINISTIC SQL CHECK
class AvailabilityQuery(BaseModel):
    intent: str = Field(description="Either 'CHECK_AVAILABILITY', 'LIST_BOOKINGS', or 'OTHER'")
    property_name: str | None = Field(
        default=None,
        description="Specific villa/room name if asked, or null if asking about all properties",
    )
    start_date: str | None = Field(default=None, description="YYYY-MM-DD start/check-in date")
    end_date: str | None = Field(
        default=None,
        description="YYYY-MM-DD end/check-out date (if only 1 night is asked, set to next day)",
    )


def answer_dm_enquiry(user_question: str) -> str:
    today_str = date.today().strftime("%Y-%m-%d (%A)")
    known_props = ", ".join(ALL_PROPERTIES)

    prompt = f"""
    Today's date is {today_str}.
    Known properties at Ay'sh Homes: {known_props}.
    Extract the user's booking enquiry parameters from this message:
    "{user_question}"
    """

    response = gemini_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=AvailabilityQuery,
            temperature=0.0,
        ),
    )

    parsed = AvailabilityQuery.model_validate_json(response.text)

    if parsed.intent == "OTHER" or not parsed.start_date:
        return (
            "Ask me about availability or bookings, for example:\n"
            "• _Is Ay'sh Hut free from Dec 23 to Dec 25?_\n"
            "• _Which rooms are free next weekend?_\n"
            "• _Show all bookings in December_"
        )

    start_dt = parsed.start_date
    # Default to a 1-night stay if the user only asked about a single date
    end_dt = parsed.end_date if parsed.end_date and parsed.end_date > start_dt else (
        date.fromisoformat(start_dt).fromordinal(date.fromisoformat(start_dt).toordinal() + 1).isoformat()
    )

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        # Standard hotel overlap logic: existing check_in < requested check_out AND existing check_out > requested check_in
        conflicts = conn.execute(
            """
            SELECT guest_name, property_name, check_in, check_out, balance_amount
            FROM bookings
            WHERE status = 'CONFIRMED'
              AND check_in < ?
              AND check_out > ?
            ORDER BY check_in ASC
            """,
            (end_dt, start_dt),
        ).fetchall()

    if parsed.intent == "LIST_BOOKINGS":
        if not conflicts:
            return f"No confirmed bookings found between *{start_dt}* and *{end_dt}*."
        lines = [f"*Bookings ({start_dt} to {end_dt}):*"]
        for row in conflicts:
            lines.append(
                f"• *{row['property_name']}*: {row['guest_name']} ({row['check_in']} → {row['check_out']}) | Bal: ₹{row['balance_amount']}"
            )
        return "\n".join(lines)

    # CHECK_AVAILABILITY
    booked_map = {}
    for row in conflicts:
        booked_map.setdefault(row["property_name"].lower(), []).append(row)

    # Case A: User asked about one specific property
    if parsed.property_name:
        target = parsed.property_name.strip()
        matches = booked_map.get(target.lower(), [])
        if not matches:
            return f"✅ *{target}* is *FREE* from *{start_dt}* to *{end_dt}*."
        details = "\n".join(
            f"  - Booked by *{r['guest_name']}* ({r['check_in']} → {r['check_out']})" for r in matches
        )
        return f"❌ *{target}* is *NOT available* ({start_dt} to {end_dt}):\n{details}"

    # Case B: User asked across all villas/rooms
    free_props = [p for p in ALL_PROPERTIES if p.lower() not in booked_map]
    reply_lines = [f"*Availability for {start_dt} → {end_dt}:*"]

    if free_props:
        reply_lines.append("✅ *Free:* " + ", ".join(free_props))
    else:
        reply_lines.append("❌ *No properties are free for these dates.*")

    if conflicts:
        reply_lines.append("\n*Already Booked:*")
        for r in conflicts:
            reply_lines.append(f"• {r['property_name']} — {r['guest_name']} ({r['check_in']} → {r['check_out']})")

    return "\n".join(reply_lines)


# 4. WHATSAPP LISTENER (NEONIZE)
init_db()
wa_client = NewClient("whatsapp_session.db")


@wa_client.event(ConnectedEv)
def on_connected(client: NewClient, _: ConnectedEv):
    print("✅ WhatsApp Booking Assistant is online!")


@wa_client.event(MessageEv)
def on_message(client: NewClient, event: MessageEv):
    # Ignore messages sent by the bot itself
    if event.Info.MessageSource.IsFromMe:
        return

    chat_jid = str(event.Info.MessageSource.Chat)
    sender_jid = str(event.Info.MessageSource.Sender)
    text = extract_text(event.Message)

    if not text:
        return

    # A. GROUP CHAT: Silently capture formatted booking confirmations
    if chat_jid == TARGET_GROUP_JID:
        parse_and_store_booking(text)
        return

    # B. PERSONAL DM: Reply only to whitelisted numbers
    if not event.Info.MessageSource.IsGroup and sender_jid in ALLOWED_USERS:
        try:
            reply_text = answer_dm_enquiry(text)
        except Exception as e:
            reply_text = f"⚠️ Error checking availability: {e}"
        client.reply_message(reply_text, event)


if __name__ == "__main__":
    wa_client.connect()