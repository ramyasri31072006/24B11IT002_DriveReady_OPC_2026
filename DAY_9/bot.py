import asyncio
import logging
import os
import uuid

from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters,
)
from langgraph.errors import GraphRecursionError
from langgraph.types import Command

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.FileHandler("team.log", encoding="utf-8"), logging.StreamHandler()],
)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("techfix")

from team import graph  # noqa: E402

OWNER_CHAT_ID = int(os.environ["OWNER_CHAT_ID"])
# Maps a paused LangGraph thread to the customer Telegram chat.
pending = {}

def run_team(payload, thread_id):
    config = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": 15,
    }
    return graph.invoke(payload, config)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Hi! I'm the TechFix Electronics Repair Center assistant. "
        "Ask about smartphone or laptop repairs, or submit a repair request."
    )

async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        f"Your Telegram chat ID is {update.effective_chat.id}"
    )

async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    message = update.message.text.strip()

    # Owner identity is determined by Telegram chat ID, not by typing "Owner:".
    if chat_id == OWNER_CHAT_ID:
        message = "Owner: " + message
    else:
        message = message.removeprefix("Owner:").strip()

    thread_id = str(uuid.uuid4())
    log.info("Telegram request received from %s", "owner" if chat_id == OWNER_CHAT_ID else "customer")

    try:
        result = await asyncio.to_thread(
            run_team, {"message": message, "done": []}, thread_id
        )
    except GraphRecursionError:
        await update.message.reply_text(
            "Sorry, that took longer than expected. The owner will follow up."
        )
        return
    except Exception:
        log.exception("LangGraph team error")
        await update.message.reply_text(
            "Sorry, something went wrong. Please try again in a moment."
        )
        return

    if "__interrupt__" in result:
        request = result["__interrupt__"][0].value["repair_request"]
        pending[thread_id] = chat_id
        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("Approve", callback_data=f"yes|{thread_id}"),
            InlineKeyboardButton("Decline", callback_data=f"no|{thread_id}"),
        ]])
        await context.bot.send_message(
            OWNER_CHAT_ID,
            "New TechFix repair intake:\n"
            f"Customer: {request['name']}\n"
            f"Device: {request['device_type']}\n"
            f"Service: {request['service_name']}\n"
            f"Quantity: {request['quantity']}\n"
            f"Preferred date: {request['preferred_date']}\n"
            f"Problem: {request['problem_description']}\n\n"
            "Approval saves an intake request only; it does not confirm final price or repair time.",
            reply_markup=keyboard,
        )

    await update.message.reply_text(
        result.get("reply", "Thanks for contacting TechFix. I'll check with the owner.")
    )

async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    if query.from_user.id != OWNER_CHAT_ID:
        await query.answer("Only the configured owner can approve this request.", show_alert=True)
        return

    answer, thread_id = query.data.split("|", 1)
    customer_chat_id = pending.pop(thread_id, None)
    if customer_chat_id is None:
        await query.edit_message_text("This request was already handled or the bot was restarted.")
        return

    try:
        result = await asyncio.to_thread(
            run_team, Command(resume=answer), thread_id
        )
        status = "Approved" if answer == "yes" else "Declined"
        await query.edit_message_text(query.message.text + f"\n\n{status}")
        await context.bot.send_message(
            customer_chat_id,
            result.get("reply", "The owner has reviewed your repair intake request."),
        )
    except Exception:
        log.exception("Owner approval handling failed")
        await query.edit_message_text(query.message.text + "\n\nProcessing error. Please contact the owner.")

def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("Missing TELEGRAM_BOT_TOKEN in .env")
    if not os.getenv("OWNER_CHAT_ID"):
        raise RuntimeError("Missing OWNER_CHAT_ID in .env")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CallbackQueryHandler(on_button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
