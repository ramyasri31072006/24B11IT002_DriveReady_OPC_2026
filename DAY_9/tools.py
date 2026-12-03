import csv
import logging
import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

import chromadb
import gspread
from dotenv import load_dotenv
from langchain.tools import tool
from langchain_groq import ChatGroq

load_dotenv()
log = logging.getLogger("techfix")

API_KEY = os.getenv("GROQ_API_KEY") or os.getenv("GROK_API_KEY")
if not API_KEY:
    raise RuntimeError("Missing Groq API key. Add GROQ_API_KEY to your .env file.")

llm = ChatGroq(
    model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
    temperature=0.2,
    max_retries=3,
    api_key=API_KEY,
)

SERVICES = [
    "screen replacement",
    "battery replacement",
    "software troubleshooting",
]

# These are practice/demo estimates only, not official or confirmed TechFix prices.
PRACTICE_ESTIMATES = {
    "screen replacement": 1500,
    "battery replacement": 1000,
    "software troubleshooting": 500,
}

HOURS = {
    "monday": "open",
    "tuesday": "open",
    "wednesday": "open",
    "thursday": "open",
    "friday": "open",
    "saturday": "open",
    "sunday": "closed",
}

FAQS = {
    "business": "TechFix Electronics Repair Center repairs smartphones and laptops.",
    "services": "TechFix offers screen replacement, battery replacement, and software troubleshooting for supported devices.",
    "diagnosis": "Every device must be diagnosed before repair.",
    "pricing": "The final repair cost depends on the device condition. An exact final price cannot be confirmed before diagnosis.",
    "repair_time": "Repair completion times cannot be guaranteed before the device has been diagnosed.",
    "working_days": "TechFix is open Monday through Saturday and closed on Sunday. Exact opening hours are not specified.",
    "unknown": "For information not listed here, tell the customer: I'll check with the owner.",
}

# Persistent local FAQ vector store.
Path("data").mkdir(exist_ok=True)
chroma = chromadb.PersistentClient(path="data/chroma")
faq_collection = chroma.get_or_create_collection(name="techfix_faq")
faq_collection.upsert(
    ids=list(FAQS.keys()),
    documents=list(FAQS.values()),
)

@tool
def check_repair_services(device_type: str) -> str:
    """List TechFix repair services for a smartphone or laptop."""
    device = device_type.strip().lower()
    if device not in {"smartphone", "laptop"}:
        return "TechFix repairs smartphones and laptops. Please specify smartphone or laptop."
    return f"TechFix accepts {device} repairs. Services: {', '.join(SERVICES)}."

@tool
def get_estimated_price(service_name: str, quantity: int = 1) -> str:
    """Return a practice estimate only; it is not a confirmed repair quote."""
    service = service_name.strip().lower()
    if quantity < 1:
        return "Quantity must be at least 1."
    amount = PRACTICE_ESTIMATES.get(service)
    if amount is None:
        return "I don't have an estimate for that service. I'll check with the owner."
    return (
        f"Practice estimate only: Rs {amount * quantity}. This is not an official "
        "or confirmed price. Every device needs diagnosis, and the final cost "
        "depends on its condition."
    )

@tool
def is_open(day: str) -> str:
    """Check whether TechFix is open on a given weekday."""
    status = HOURS.get(day.strip().lower())
    if status == "open":
        return f"TechFix is open on {day.title()}. Exact opening hours are not specified."
    if status == "closed":
        return "TechFix is closed on Sunday."
    return "Please provide a weekday name."

@tool
def search_faq(question: str) -> str:
    """Search TechFix FAQs about services, diagnosis, pricing, repair timing, and working days."""
    result = faq_collection.query(query_texts=[question], n_results=3)
    docs = result.get("documents", [[]])[0]
    if not docs:
        return "I don't have confirmed information about that. I'll check with the owner."
    return "\n".join(docs)

def save_repair_request(request: dict) -> None:
    """Save an owner-approved repair intake to Google Sheets, with CSV fallback."""
    row = [
        request["name"], request["device_type"], request["service_name"],
        request["quantity"], request["preferred_date"],
        request["problem_description"],
    ]
    sheet_id = os.getenv("SHEET_ID")
    credentials_file = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "credentials.json")

    if sheet_id and Path(credentials_file).exists():
        try:
            client = gspread.service_account(filename=credentials_file)
            sheet = client.open_by_key(sheet_id).sheet1
            if not sheet.get_all_values():
                sheet.append_row([
                    "Name", "Device", "Service", "Quantity",
                    "Preferred date", "Problem description",
                ])
            sheet.append_row(row)
            log.info("Google Sheets: repair intake saved for %s", request["name"])
            return
        except Exception:
            log.exception("Google Sheets save failed; falling back to CSV")

    csv_path = Path("data/repair_requests.csv")
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    is_new = not csv_path.exists()
    with csv_path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if is_new:
            writer.writerow([
                "name", "device_type", "service_name", "quantity",
                "preferred_date", "problem_description",
            ])
        writer.writerow(row)
    log.info("CSV fallback: repair intake saved for %s", request["name"])

def send_owner_email(subject: str, body: str) -> None:
    """Email the owner when Gmail settings are configured."""
    sender = os.getenv("GMAIL_ADDRESS")
    password = os.getenv("GMAIL_APP_PASSWORD")
    recipient = os.getenv("OWNER_EMAIL")
    if not all([sender, password, recipient]):
        log.info("Email not sent: Gmail environment settings are not configured.")
        return

    message = EmailMessage()
    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, password)
            server.send_message(message)
        log.info("Owner email sent: %s", subject)
    except Exception:
        log.exception("Owner email failed")
