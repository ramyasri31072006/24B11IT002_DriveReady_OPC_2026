import os
from typing import Literal

from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition

load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY") or os.getenv("GROK_API_KEY")
if not API_KEY:
    raise RuntimeError(
        "Groq API key not found. Add GROQ_API_KEY=your_key to your .env file."
    )

MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

# These are practice/demo estimates only, not confirmed TechFix prices.
PRACTICE_ESTIMATES = {
    "screen replacement": 1500,
    "battery replacement": 1000,
    "software troubleshooting": 500,
}

@tool
def check_repair_services(device_type: Literal["smartphone", "laptop"]) -> str:
    """Check the repair services offered for a smartphone or laptop."""
    services = (
        "screen replacement, battery replacement, and software troubleshooting"
    )
    return f"TechFix accepts {device_type} repairs. Available service categories: {services}."

@tool
def get_estimated_price(service_name: str, quantity: int = 1) -> str:
    """Give a non-binding practice estimate for a listed repair service."""
    key = service_name.strip().lower()
    if key not in PRACTICE_ESTIMATES:
        return "I don't have an estimate for that service. I'll check with the owner."
    if quantity < 1:
        return "Quantity must be at least 1."
    amount = PRACTICE_ESTIMATES[key] * quantity
    return (
        f"Practice estimate only: ₹{amount}. The actual cost depends on the "
        "device condition and must be confirmed after diagnosis."
    )

@tool
def check_business_hours(day: str) -> str:
    """Check whether TechFix is open on a given day."""
    day = day.strip().lower()
    if day in {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday"}:
        return f"TechFix is open on {day.title()}. Exact opening hours are not specified."
    if day == "sunday":
        return "TechFix is closed on Sunday."
    return "I couldn't identify that day. Please provide a weekday name."

@tool
def get_repair_policy(topic: str) -> str:
    """Explain TechFix repair policies about diagnosis, costs, timing, or services."""
    topic = topic.strip().lower()
    if any(word in topic for word in ("price", "cost", "fee", "estimate")):
        return "The device must be diagnosed first. The final repair cost depends on its condition; exact prices cannot be guaranteed before diagnosis."
    if any(word in topic for word in ("time", "duration", "when", "finish", "ready")):
        return "Repair completion time cannot be guaranteed before the device has been diagnosed."
    if any(word in topic for word in ("diagnos", "inspect", "check")):
        return "Every device must be diagnosed before repair."
    if any(word in topic for word in ("service", "repair", "device")):
        return "TechFix repairs smartphones and laptops, including screen replacement, battery replacement, and software troubleshooting."
    return "I don't have confirmed information about that. I'll check with the owner."

@tool
def prepare_repair_request(
    customer_name: str,
    device_type: Literal["smartphone", "laptop"],
    service_name: str,
    preferred_date: str,
    problem_description: str,
    customer_confirmation: str,
) -> str:
    """Prepare a repair-request summary only after the customer explicitly confirms with YES."""
    if customer_confirmation.strip().upper() != "YES":
        return "I haven't prepared the repair request. Please review the details and explicitly reply YES if they are correct."
    allowed = set(PRACTICE_ESTIMATES)
    service = service_name.strip().lower()
    if service not in allowed:
        return "That service is not in the listed TechFix service categories. I'll check with the owner."
    return (
        "Repair request details prepared (not yet booked or saved): "
        f"name={customer_name}; device={device_type}; service={service}; "
        f"preferred date={preferred_date}; issue={problem_description}. "
        "The device still requires diagnosis before repair and final cost confirmation."
    )

tools = [
    check_repair_services,
    get_estimated_price,
    check_business_hours,
    get_repair_policy,
    prepare_repair_request,
]

llm = ChatGroq(
    model=MODEL_NAME,
    temperature=0.2,
    max_retries=3,
    api_key=API_KEY,
)
llm_with_tools = llm.bind_tools(tools)

SYSTEM_PROMPT = """
You are the friendly customer-support assistant for TechFix Electronics Repair Center.
Business facts:
- TechFix repairs smartphones and laptops.
- Services: screen replacement, battery replacement, and software troubleshooting.
- Every device must be diagnosed before repair.
- Final cost depends on the device condition.
- TechFix is open Monday through Saturday and closed Sunday.
- Exact opening hours are not specified.

Rules:
- Never guarantee repair completion times.
- Never present an estimate as a confirmed price or quote an exact final price before diagnosis.
- Any amounts returned by get_estimated_price are practice/demo estimates only; clearly label them as such.
- Do not invent delivery, warranty, payment, or other policies.
- If information is unknown, say: "I'll check with the owner."
- Use a friendly tone, reply in the customer's language where possible, and keep replies under 60 words.
- Use tools when they help answer the customer.
- prepare_repair_request only prepares a summary; it does not book, save, or confirm an appointment.
- Never call prepare_repair_request unless the customer has explicitly confirmed the complete details by saying YES.
"""

def chatbot(state: MessagesState):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + state["messages"]
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

builder = StateGraph(MessagesState)
builder.add_node("chatbot", chatbot)
builder.add_node("tools", ToolNode(tools))
builder.add_edge(START, "chatbot")
builder.add_conditional_edges("chatbot", tools_condition)
builder.add_edge("tools", "chatbot")
graph = builder.compile()
