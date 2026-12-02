
# ============================================================
# TECHFIX ELECTRONICS REPAIR CENTER
# DAY 6 - LANGGRAPH AI AGENT
# ============================================================

!pip -q install langgraph langchain langchain-groq langchain-community wikipedia pydantic

import os
import warnings
warnings.filterwarnings("ignore")

from typing import Annotated
from typing_extensions import TypedDict

from langchain_core.tools import tool
from langchain_core.messages import SystemMessage

from langchain_community.utilities import WikipediaAPIWrapper
from langchain_community.tools import WikipediaQueryRun

from langgraph.graph.message import add_messages
from langgraph.graph import StateGraph, START
from langgraph.prebuilt import ToolNode, tools_condition

from langchain_groq import ChatGroq
from groq import Groq

from IPython.display import Image, display


# ============================================================
# 1. TECHFIX BUSINESS INFORMATION
# ============================================================

SERVICES = {
    "screen replacement": 1500,
    "battery replacement": 1000,
    "software troubleshooting": 500
}

HOURS = {
    "monday": "Open",
    "tuesday": "Open",
    "wednesday": "Open",
    "thursday": "Open",
    "friday": "Open",
    "saturday": "Open",
    "sunday": "Closed"
}


# ============================================================
# 2. REPAIR SERVICES TOOL
# ============================================================

@tool
def check_repair_services(device_type: str) -> str:
    """Check repair services available for smartphones and laptops."""

    device = device_type.lower().strip()

    if device in ["smartphone", "phone", "mobile"]:
        return (
            "TechFix provides smartphone screen replacement, "
            "battery replacement and software troubleshooting."
        )

    elif device == "laptop":
        return (
            "TechFix provides laptop repair services, "
            "including battery replacement and software troubleshooting. "
            "Other repairs require checking with the owner."
        )

    return "Please specify smartphone or laptop."


# ============================================================
# 3. REPAIR PRICE ESTIMATION TOOL
# ============================================================

@tool
def get_estimated_price(service_name: str, quantity: int = 1) -> str:
    """Get a sample repair cost estimate. Final cost requires diagnosis."""

    service = service_name.lower().strip()

    if service not in SERVICES:
        return "Service price unavailable. I'll check with the owner."

    if quantity < 1:
        return "Quantity must be at least 1."

    total = SERVICES[service] * quantity

    return (
        f"Estimated cost for {quantity} {service}: Rs. {total}. "
        "This is only a sample estimate. "
        "Final repair cost depends on device diagnosis."
    )


# ============================================================
# 4. BUSINESS WORKING DAYS TOOL
# ============================================================

@tool
def check_business_hours(day: str) -> str:
    """Check TechFix working days."""

    day_name = day.lower().strip()

    if day_name not in HOURS:
        return "Please provide a valid weekday."

    return (
        f"TechFix is {HOURS[day_name].lower()} "
        f"on {day_name.title()}."
    )


# ============================================================
# 5. REPAIR POLICY TOOL
# ============================================================

@tool
def get_repair_policy(topic: str) -> str:
    """Retrieve TechFix repair policies."""

    topic = topic.lower()

    if "diagnosis" in topic or "price" in topic:
        return (
            "Every device requires diagnosis before repair. "
            "Final repair costs depend on device condition."
        )

    elif "time" in topic or "duration" in topic:
        return (
            "Repair completion time depends on device condition "
            "and required repair. TechFix does not guarantee "
            "a fixed repair completion time."
        )

    elif "service" in topic or "repair" in topic:
        return (
            "TechFix repairs smartphones and laptops. "
            "Available services include screen replacement, "
            "battery replacement and software troubleshooting."
        )

    elif "working" in topic or "day" in topic:
        return "TechFix is open Monday through Saturday."

    return "I'll check with the owner."


# ============================================================
# 6. REPAIR REQUEST TOOL
# ============================================================

@tool
def prepare_repair_request(
    customer_name: str,
    device_type: str,
    service_name: str,
    quantity: int,
    preferred_date: str,
    problem_description: str,
    customer_confirmation: str
) -> str:
    """Prepare a repair request only after customer confirms all details."""

    if customer_confirmation.strip().upper() != "YES":
        return (
            "Repair request was not submitted. "
            "Please confirm the details first."
        )

    if not all([
        customer_name.strip(),
        preferred_date.strip(),
        problem_description.strip()
    ]):
        return "Please provide all required repair details."

    if quantity < 1:
        return "Quantity must be at least 1."

    device = device_type.lower().strip()
    service = service_name.lower().strip()

    if device not in ["smartphone", "laptop"]:
        return "Please specify smartphone or laptop."

    if service not in SERVICES:
        return "Service unavailable. I'll check with the owner."

    return (
        "Repair request prepared successfully!\n"
        f"Customer: {customer_name}\n"
        f"Device: {device}\n"
        f"Service: {service}\n"
        f"Quantity: {quantity}\n"
        f"Preferred date: {preferred_date}\n"
        f"Problem: {problem_description}\n"
        "This is a repair request, not a confirmed appointment. "
        "Final price and repair timing require diagnosis."
    )


# ============================================================
# 7. WIKIPEDIA TOOL
# ============================================================

wiki_wrapper = WikipediaAPIWrapper(
    top_k_results=1,
    doc_content_chars_max=300
)

wiki_tool = WikipediaQueryRun(
    api_wrapper=wiki_wrapper
)


# ============================================================
# 8. COMBINE ALL TOOLS
# ============================================================

techfix_tools = [
    check_repair_services,
    get_estimated_price,
    check_business_hours,
    get_repair_policy,
    prepare_repair_request,
    wiki_tool
]

print("Total TechFix tools:", len(techfix_tools))


# ============================================================
# 9. DEFINE LANGGRAPH STATE
# ============================================================

class State(TypedDict):
    messages: Annotated[list, add_messages]


# ============================================================
# 10. GET GROQ API KEY
# ============================================================

api_key = None

try:
    from google.colab import userdata

    api_key = (
        userdata.get("GROK_API_KEY")
        or userdata.get("GROQ_API_KEY")
    )

except Exception:
    pass

if not api_key:
    api_key = os.environ.get("GROQ_API_KEY")

if not api_key:
    from getpass import getpass
    api_key = getpass("Enter Groq API Key: ")

if not api_key:
    raise ValueError("Groq API key is missing.")


# ============================================================
# 11. SELECT AVAILABLE GROQ MODEL
# ============================================================

groq_raw = Groq(api_key=api_key)

available_models = [
    model.id for model in groq_raw.models.list().data
]

chosen_model = None

for candidate in [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "llama3-8b-8192"
]:

    if candidate in available_models:
        chosen_model = candidate
        break

if not chosen_model and available_models:
    chosen_model = available_models[0]

if not chosen_model:
    raise ValueError("No available Groq model found.")

print("Selected Model:", chosen_model)


# ============================================================
# 12. INITIALIZE GROQ LLM
# ============================================================

llm = ChatGroq(
    groq_api_key=api_key,
    model_name=chosen_model,
    temperature=0.0
)


# ============================================================
# 13. BIND TOOLS TO LLM
# ============================================================

llm_with_tools = llm.bind_tools(
    tools=techfix_tools
)


# ============================================================
# 14. TECHFIX SYSTEM PROMPT
# ============================================================

SYSTEM = """
You are a friendly AI customer support assistant
for TechFix Electronics Repair Center.

BUSINESS INFORMATION:
- TechFix repairs smartphones and laptops.
- Services include screen replacement,
  battery replacement and software troubleshooting.
- TechFix is open Monday through Saturday.
- Every device requires diagnosis before repair.

RULES:
1. Use appropriate tools for business information.
2. Never guarantee repair completion times.
3. Never quote final exact prices before diagnosis.
4. Clearly identify prices as sample estimates.
5. Never invent business information.
6. Never claim a repair request is an appointment confirmation.
7. Only prepare a repair request after explicit customer confirmation.
8. Ask for missing details before preparing a request.
9. If information is unavailable, say:
   "I'll check with the owner."

RESPONSE STYLE:
- Friendly and professional.
- Under 60 words.
- Reply in English or Telugu according to the customer.
"""


# ============================================================
# 15. DEFINE CHATBOT NODE
# ============================================================

def chatbot(state: State):

    messages = [
        SystemMessage(content=SYSTEM)
    ] + state["messages"]

    response = llm_with_tools.invoke(messages)

    return {
        "messages": [response]
    }


# ============================================================
# 16. CREATE GRAPH BUILDER
# ============================================================

graph_builder = StateGraph(State)

graph_builder.add_node(
    "chatbot",
    chatbot
)

tool_node = ToolNode(
    tools=techfix_tools
)

graph_builder.add_node(
    "tools",
    tool_node
)


# ============================================================
# 17. ADD CONDITIONAL EDGES
# ============================================================

graph_builder.add_conditional_edges(
    "chatbot",
    tools_condition
)

graph_builder.add_edge(
    "tools",
    "chatbot"
)

graph_builder.add_edge(
    START,
    "chatbot"
)


# ============================================================
# 18. COMPILE GRAPH
# ============================================================

graph = graph_builder.compile()

print("TechFix LangGraph Agent Ready!")


# ============================================================
# 19. VISUALIZE GRAPH
# ============================================================

try:
    display(
        Image(
            graph.get_graph().draw_mermaid_png()
        )
    )

except Exception as e:
    print("Graph visualization unavailable:", e)


# ============================================================
# 20. TEST CUSTOMER QUESTIONS
# ============================================================

test_inputs = [

    "Hi! Do you repair smartphones?",

    "How much for 2 screen replacements?",

    "Are you open on Sunday?",

    "What is your repair diagnosis policy?",

    "Can you guarantee my phone will be repaired in 2 hours?",

    "What is a lithium-ion battery?"
]

for user_msg in test_inputs:

    print("\n" + "=" * 60)
    print("CUSTOMER:", user_msg)
    print("=" * 60)

    events = graph.stream(
        {
            "messages": [
                ("user", user_msg)
            ]
        },
        stream_mode="values"
    )

    for event in events:
        event["messages"][-1].pretty_print()


# ============================================================
# 21. INTERACTIVE TECHFIX CHATBOT
# ============================================================

history = []

print("\nWelcome to TechFix Electronics Repair Center!")
print("Type 'exit' to stop the chatbot.")

while True:

    user_input = input("\nYou: ").strip()

    if user_input.lower() in ("exit", "bye", "quit"):

        print("Bot: Thank you for visiting TechFix!")
        break

    if not user_input:
        continue

    try:

        result = graph.invoke(
            {
                "messages": history + [
                    ("user", user_input)
                ]
            }
        )

        history = result["messages"]

        print(
            "Bot:",
            history[-1].content
        )

    except Exception as e:

        print("Error:", e)
        print("Please try again.")
