# TechFix Electronics Repair Center — AI Customer Support Agent

A conversational customer-support assistant for the fictional **TechFix Electronics Repair Center**, built with LangGraph, LangChain, and Groq.

## Project features

- Answers questions about smartphone and laptop repairs.
- Explains screen replacement, battery replacement, and software troubleshooting.
- Checks the business's known weekly opening days.
- Shares clearly labelled practice estimates when relevant.
- Explains diagnosis-first and repair-time policies.
- Can prepare a repair-request summary after the customer explicitly confirms the details.

## Business information

- **Business:** TechFix Electronics Repair Center
- **Devices:** Smartphones and laptops
- **Services:** Screen replacement, battery replacement, software troubleshooting
- **Diagnosis:** Every device requires diagnosis before repair.
- **Pricing:** Final cost depends on the device condition.
- **Working days:** Monday through Saturday
- **Sunday:** Closed

Exact opening hours are not specified.

## Tools

1. `check_repair_services` — lists service categories for smartphones or laptops.
2. `get_estimated_price` — returns practice/demo estimates, not confirmed prices.
3. `check_business_hours` — checks the known open/closed day information.
4. `get_repair_policy` — answers questions about diagnosis, costs, timing, and services.
5. `prepare_repair_request` — prepares a request summary only after explicit customer confirmation. It does not book or save an appointment.

## Project structure

```text
TechFix_Electronics_Repair_Center/
├── app.py
├── techfix_agent.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── tests/
    └── test_questions.csv
```

## Setup

### 1. Create and activate a virtual environment

```bash
python -m venv .venv
```

Windows:

```bash
.venv\\Scripts\\activate
```

macOS/Linux:

```bash
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure the Groq API key

Copy `.env.example` to `.env`, then add your own Groq API key:

```env
GROQ_API_KEY=your_actual_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

Keep `.env` private. Do not upload it to GitHub.

### 4. Run the assistant

```bash
python app.py
```

Type `exit` to stop the chat.

## Example questions

- Do you repair smartphone screens?
- Do you replace laptop batteries?
- Is TechFix open on Saturday?
- Can you guarantee my phone will be ready tomorrow?
- What affects the final repair cost?

## Important project behaviour

- A device must be diagnosed before repair.
- Practice estimates are not actual or guaranteed prices.
- The assistant must not promise repair completion times.
- Unknown policies must be referred to the owner.
- Preparing a repair-request summary does not mean that a booking has been made.
