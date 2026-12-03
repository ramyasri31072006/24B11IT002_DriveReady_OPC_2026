import logging
from typing import Literal, Optional

from langchain.agents import create_agent
from langgraph.types import interrupt
from pydantic import BaseModel, Field

from tools import (
    llm, check_repair_services, get_estimated_price, is_open,
    search_faq, save_repair_request, send_owner_email,
)

log = logging.getLogger("techfix")

class RepairRequest(BaseModel):
    name: str = Field(description="Customer's name")
    device_type: Literal["smartphone", "laptop"]
    service_name: Literal[
        "screen replacement",
        "battery replacement",
        "software troubleshooting",
    ]
    quantity: int = Field(ge=1)
    preferred_date: str = Field(description="Preferred drop-off date stated by the customer")
    problem_description: str = Field(description="Short description of the device problem")

class RepairCheck(BaseModel):
    complete: bool = Field(
        description="True only when name, device type, service, quantity, preferred date and problem description are all provided"
    )
    request: Optional[RepairRequest] = None

SALES_PROMPT = """You are Sales & Support for TechFix Electronics Repair Center.
Use check_repair_services, get_estimated_price, is_open and search_faq when useful.
TechFix repairs smartphones and laptops. Services: screen replacement, battery
replacement and software troubleshooting.
Every device must be diagnosed before repair. Final cost depends on device condition.
Never guarantee repair completion times or present practice estimates as actual prices.
For a repair intake, collect customer name, device type, service, quantity,
preferred date and problem description. Ask for missing details.
When all details are present, explain that the request will be sent to the owner
for approval. Do not say the repair is booked or confirmed.
Exact opening hours are not specified. Unknown information: "I'll check with the owner."
Keep replies friendly and under 60 words."""

sales_agent = create_agent(
    model=llm,
    tools=[check_repair_services, get_estimated_price, is_open, search_faq],
    system_prompt=SALES_PROMPT,
)
checker = llm.with_structured_output(RepairCheck)

def sales(state: dict) -> dict:
    result = sales_agent.invoke({
        "messages": [{"role": "user", "content": state["message"]}]
    })
    update = {
        "reply": result["messages"][-1].content,
        "done": state.get("done", []) + ["sales"],
    }
    check = checker.invoke(state["message"])
    if check.complete and check.request:
        update["repair_request"] = check.request.model_dump()
    log.info("sales: complete_request=%s", "repair_request" in update)
    return update

def marketing(state: dict) -> dict:
    post = llm.invoke([
        (
            "system",
            "Write a short, friendly social-media draft for TechFix Electronics "
            "Repair Center. Mention smartphone/laptop repair services where useful. "
            "Do not invent prices, discounts, warranties, or opening hours. "
            "Under 40 words. Draft only; do not publish.",
        ),
        ("human", state["message"]),
    ]).content
    log.info("marketing: draft prepared")
    return {
        "post": post,
        "reply": "Draft post for owner review:\n" + post,
        "done": state.get("done", []) + ["marketing"],
    }

def owner_approval(state: dict) -> dict:
    decision = interrupt({
        "question": "Approve saving this TechFix repair intake request?",
        "repair_request": state["repair_request"],
    })
    approved = str(decision).strip().lower() in {"yes", "y"}
    log.info("owner_approval: approved=%s", approved)
    return {"approved": approved}

def operations(state: dict) -> dict:
    request = state["repair_request"]
    save_repair_request(request)
    receipt = (
        "TECHFIX REPAIR INTAKE\n"
        f"Customer: {request['name']}\n"
        f"Device: {request['device_type']}\n"
        f"Service: {request['service_name']}\n"
        f"Quantity: {request['quantity']}\n"
        f"Preferred date: {request['preferred_date']}\n"
        f"Problem: {request['problem_description']}\n\n"
        "Status: Intake saved after owner approval.\n"
        "The device still needs diagnosis. Final price and repair completion time are not confirmed."
    )
    send_owner_email(
        f"TechFix repair intake: {request['name']}",
        receipt,
    )
    log.info("operations: approved intake saved")
    return {
        "invoice": receipt,
        "reply": "Your repair intake request has been approved and saved.\n\n" + receipt,
        "done": state.get("done", []) + ["operations"],
    }

def decline(state: dict) -> dict:
    log.info("owner declined repair intake")
    return {
        "reply": "The owner has not approved this repair intake request, so it was not saved. I'll check with the owner about the next step.",
        "done": state.get("done", []) + ["decline"],
    }
