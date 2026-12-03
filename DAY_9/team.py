import json
import logging
from typing import Literal

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from tools import llm
from agents import sales, marketing, owner_approval, operations, decline

log = logging.getLogger("techfix")

class TeamState(TypedDict, total=False):
    message: str
    reply: str
    repair_request: dict
    approved: bool
    invoice: str
    post: str
    done: list
    next: str

class Decision(BaseModel):
    next: Literal["marketing", "sales", "operations", "FINISH"]
    reason: str = Field(description="One short reason for the routing decision")

SUPERVISOR_PROMPT = """You supervise the TechFix Electronics Repair Center team.
Choose the next role:
- marketing: only when the OWNER asks for a social-media draft (message begins Owner:).
- sales: when a CUSTOMER asks about repairs or wants to submit a repair intake.
- operations: only when a complete repair_request exists and has not been processed.
- FINISH: when the request has been handled.
Each worker acts at most once per request. Never route a customer to marketing.
Operations must always go through owner_approval."""

decider = llm.with_structured_output(Decision)

def supervisor(state: TeamState) -> dict:
    done = state.get("done", [])
    if "approved" in state or "operations" in done or "decline" in done:
        nxt, reason = "FINISH", "repair intake flow is complete"
    elif "marketing" in done:
        nxt, reason = "FINISH", "marketing draft is ready for owner review"
    elif "sales" in done and not state.get("repair_request"):
        nxt, reason = "FINISH", "customer question has been answered"
    elif state.get("repair_request") and "sales" in done:
        nxt, reason = "operations", "complete repair intake needs owner approval"
    else:
        summary = {
            "message": state["message"],
            "done": done,
            "has_repair_request": bool(state.get("repair_request")),
        }
        decision = decider.invoke([
            ("system", SUPERVISOR_PROMPT),
            ("human", json.dumps(summary)),
        ])
        nxt, reason = decision.next, decision.reason
    log.info("supervisor -> %s (%s)", nxt, reason)
    return {"next": nxt}

def route(state: TeamState) -> str:
    return state["next"]

def after_approval(state: TeamState) -> str:
    return "operations" if state.get("approved") else "decline"

builder = StateGraph(TeamState)
for name, fn in [
    ("supervisor", supervisor),
    ("sales", sales),
    ("marketing", marketing),
    ("owner_approval", owner_approval),
    ("operations", operations),
    ("decline", decline),
]:
    builder.add_node(name, fn)

builder.add_edge(START, "supervisor")
builder.add_conditional_edges("supervisor", route, {
    "sales": "sales",
    "marketing": "marketing",
    "operations": "owner_approval",
    "FINISH": END,
})
builder.add_conditional_edges(
    "owner_approval",
    after_approval,
    {"operations": "operations", "decline": "decline"},
)
for name in ["sales", "marketing", "operations", "decline"]:
    builder.add_edge(name, "supervisor")

graph = builder.compile(checkpointer=InMemorySaver())
