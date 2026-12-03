# TechFix Electronics Repair Center — Multi-Agent Telegram Assistant

A Day 9 customer-support project for **TechFix Electronics Repair Center**, built with LangGraph, LangChain, Groq, ChromaDB, and Telegram. It supports customer repair enquiries, owner-created marketing drafts, owner approval of repair intake requests, Google Sheets/CSV storage, and optional owner email notifications.

## Repository structure

```text
TechFix_Electronics_Repair_Center/
├── .gitignore
├── README.md
├── agents.py
├── bot.py
├── requirements.txt
├── team.py
└── tools.py
```

## Team roles

- **Supervisor:** Routes customer and owner requests to the right agent.
- **Sales & Support:** Answers repair questions and collects repair intake details.
- **Marketing:** Creates social-media drafts for the owner; it does not publish them.
- **Owner Approval:** Sends an approval request before saving a complete repair intake.
- **Operations:** Saves an approved intake to Google Sheets, or to CSV if Sheets is not configured, and emails the owner when Gmail settings are configured.

## TechFix business information

- Repairs smartphones and laptops.
- Services: screen replacement, battery replacement, and software troubleshooting.
- Every device must be diagnosed before repair.
- Final repair cost depends on the device condition.
- Open Monday through Saturday; closed Sunday.
- Exact opening hours are not specified.

## Setup

### 1. Install Python

Use Python 3.10 or newer.

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env` and fill in your own values:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
OWNER_CHAT_ID=your_telegram_chat_id
SHEET_ID=your_google_sheet_id
GMAIL_ADDRESS=your_gmail_address
GMAIL_APP_PASSWORD=your_gmail_app_password
OWNER_EMAIL=owner_email_address
```

Only the Groq key, Telegram bot token, and owner chat ID are needed for the Telegram bot. Google Sheets and Gmail are optional integrations.

For Google Sheets, place your Google service-account JSON file in the project folder as `credentials.json`, share the target spreadsheet with the service-account email, and set `SHEET_ID`. If Sheets is not configured or saving fails, the app writes approved requests to `data/repair_requests.csv`.

For Gmail notifications, use a Gmail App Password and keep it private.

### 4. Start the Telegram bot

```bash
python bot.py
```

Open your bot in Telegram and send `/start`. Send `/myid` to see your Telegram chat ID. Configure the owner's chat ID in `.env`.

## Example customer messages

- `Do you repair smartphone screens?`
- `Can you replace my laptop battery?`
- `Is TechFix open on Sunday?`
- `Can you guarantee my phone will be ready tomorrow?`
- `My name is Ravi. I have a smartphone. I need a screen replacement, quantity 1, on 10 December. The screen is cracked.`

## Owner workflow

The owner can message the bot to request a marketing draft. When a customer provides all repair intake details, the bot sends an approval card to the configured owner's Telegram chat. The owner can select **Approve** or **Decline**.

Approval saves the repair intake details; it does not confirm the final repair price, repair completion time, or that the repair has already been completed.

## Important project rules

- Price values returned by the estimate tool are practice/demo estimates only, not official TechFix prices.
- The device must be diagnosed before repair.
- Do not guarantee repair completion times.
- Do not invent opening hours or other business policies.
- For unknown information, reply: `I'll check with the owner.`
- Keep `.env` and `credentials.json` out of GitHub.
