# Day 6 — TechFix LangGraph AI Agent

## Project Overview

TechFix Electronics Repair Center is a customer support chatbot built using LangGraph and Groq. It uses a graph-based workflow to answer repair questions, calculate estimated costs, check working days and retrieve general technical information through Wikipedia.

## Technologies Used

- Python and Google Colab
- LangGraph and LangChain
- Groq — `openai/gpt-oss-120b`
- Wikipedia API
- Mermaid graph visualization

## Business Rules

- TechFix repairs smartphones and laptops.
- Services include screen replacement, battery replacement and software troubleshooting.
- The center operates Monday through Saturday and is closed on Sunday.
- Every device requires diagnosis before repair; final prices depend on device condition.
- Never guarantee repair completion times or invent business information.
- For unknown information, respond with “I'll check with the owner.”
- Keep responses friendly, under 60 words, in English or Telugu matching the customer.

## Setup

Install dependencies in Google Colab:

```python
!pip install -q langgraph langsmith langchain langchain-groq langchain-community wikipedia
!pip install -q "arxiv<2.0.0"
```

Create a Colab Secret named `GROK_API_KEY`, enable notebook access, and initialize the model:

```python
from google.colab import userdata
from langchain_groq import ChatGroq

groq_api_key = userdata.get("GROK_API_KEY")
llm = ChatGroq(
    groq_api_key=groq_api_key,
    model_name="openai/gpt-oss-120b",
    temperature=0.2
)
```

Do not expose API keys in notebook outputs or GitHub commits.

## Business Tools

| Tool | Purpose |
|---|---|
| `get_estimated_price` | Calculate a practice repair estimate based on service and quantity |
| `is_open` | Check whether TechFix is open on a given weekday |
| `wiki_tool` | Retrieve general technical information, not business policies |

Arxiv is initialized for practice but is not connected to the agent.

### Sample Repair Estimates

| Service | Sample estimate (INR) |
|---|---:|
| Screen replacement | 1,500 |
| Battery replacement | 1,000 |
| Software troubleshooting | 500 |

These are demonstration values, not confirmed customer prices. Final cost requires diagnosis.

## LangGraph State and Workflow

```python
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages

class State(TypedDict):
    messages: Annotated[list, add_messages]
```

The message reducer merges new messages into the conversation state. The chatbot node invokes the Groq model with the TechFix system prompt and bound tools.

```python
from langgraph.graph import StateGraph, START
from langgraph.prebuilt import ToolNode, tools_condition

llm_with_tools = llm.bind_tools(tools=tools)
graph_builder = StateGraph(State)
graph_builder.add_node("chatbot", chatbot)
graph_builder.add_node("tools", ToolNode(tools=tools))
graph_builder.add_conditional_edges("chatbot", tools_condition)
graph_builder.add_edge("tools", "chatbot")
graph_builder.add_edge(START, "chatbot")
graph = graph_builder.compile()
```

The snippet assumes the tools, system prompt and chatbot function have already been defined in the notebook.

## System Architecture

```mermaid
flowchart TD
    A([START]) --> B[Chatbot: Groq LLM + TechFix prompt]
    B --> C{Tool call required?}
    C -->|Yes| D[ToolNode: price, working days, Wikipedia]
    D --> B
    C -->|No| E([END: Customer response])
```

## Notebook Execution

| Cells | Purpose |
|---|---|
| 1–6 | Install dependencies, import modules, initialize and test external tools; optional runtime restart |
| 7–10 | Define TechFix tools, message state and graph builder |
| 11–14 | Configure Groq and bind tools |
| 15–17 | Define the system prompt, chatbot node and conditional routing |
| 18–19 | Compile and visualize the graph |
| 20–22 | Test streaming responses and display the graph |
| Additional cell | Interactive chatbot with conversation history |

## Streaming and Visualization

```python
for event in graph.stream(
    {"messages": [("user", "Are you open on Sunday?")]},
    stream_mode="values"
):
    event["messages"][-1].pretty_print()
```

Use `graph.get_graph().draw_mermaid_png()` to visualize the compiled workflow in Colab. Rendering may depend on the availability of the diagram rendering service.

## Interactive Chatbot

```python
history = []
print("Welcome to TechFix Electronics Repair Center!")

while True:
    user_input = input("\nYou: ").strip()
    if user_input.lower() in ("exit", "bye", "quit"):
        print("Bot: Thank you for visiting TechFix!")
        break
    if not user_input:
        continue
    result = graph.invoke({"messages": history + [("user", user_input)]})
    history = result["messages"]
    print("Bot:", history[-1].content)
```

History is maintained in memory during the interactive session. Type `exit`, `bye` or `quit` to stop. In Colab, use Runtime → Interrupt execution if the cell becomes unresponsive.

## Testing

| Customer question | Expected behavior |
|---|---|
| Do you repair laptops? | Confirm supported devices |
| Are you open on Sunday? | Use `is_open`; closed |
| How much for two screen replacements? | Use price tool; INR 3,000 sample estimate with diagnosis caveat |
| What is a lithium-ion battery? | Use Wikipedia for general technical information |
| Can you repair my phone in one hour? | Avoid guaranteeing completion time |
| What is your shop address? | Use the unknown-information fallback |

These are expected behaviors, not verified live test results.

## Learning Outcomes

- Define graph state using `TypedDict`, `Annotated` and `add_messages`.
- Bind custom and external tools to an LLM.
- Execute tools using `ToolNode` and route with `tools_condition`.
- Compile, visualize and stream a LangGraph workflow.
- Maintain conversational context across turns in an interactive session.
- Apply business-specific response rules and safe API key handling.

## Conclusion

Day 6 introduces explicit graph-based orchestration for the TechFix AI assistant. Unlike the Day 5 PDF-based RAG workflow, this implementation focuses on tool calling and conditional routing. Day 4 Google Sheets logging and Day 5 PDF retrieval are not integrated into this graph.
