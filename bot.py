import logging
import os
import asyncio
from collections import defaultdict, deque

from dotenv import load_dotenv
from openai import AsyncOpenAI
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.types import Message

load_dotenv()

# ---------- Configuration ----------
API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
AI_MODEL = os.getenv("AI_MODEL", "gpt-4.1-mini")
BOT_NAME = os.getenv("BOT_NAME", "AI Assistant")
OWNER_NAME = os.getenv("OWNER_NAME", "Bot Owner")
OWNER_USERNAME = os.getenv("OWNER_USERNAME", "")
SYSTEM_PROMPT = os.getenv(
    "SYSTEM_PROMPT",
    "You are a helpful, friendly Telegram AI assistant. "
    "Answer clearly and accurately. If you are unsure, say so."
)
MAX_HISTORY = int(os.getenv("MAX_HISTORY", "12"))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
log = logging.getLogger("telegram-ai-bot")

if not all([API_ID, API_HASH, BOT_TOKEN, OPENAI_API_KEY]):
    raise RuntimeError(
        "Missing environment variables. Set API_ID, API_HASH, "
        "BOT_TOKEN and OPENAI_API_KEY."
    )

app = Client(
    "telegram_ai_assistant",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN
)
ai = AsyncOpenAI(api_key=OPENAI_API_KEY)

# Temporary conversation history. It resets when the process restarts.
history = defaultdict(lambda: deque(maxlen=MAX_HISTORY * 2))


def owner_text() -> str:
    if OWNER_USERNAME:
        return f"{OWNER_NAME} (@{OWNER_USERNAME.lstrip('@')})"
    return OWNER_NAME


def chat_key(message: Message) -> str:
    # Keep private conversations separate by user. Use one shared context per group.
    if message.chat.type == "private":
        return f"private:{message.from_user.id if message.from_user else message.chat.id}"
    return f"group:{message.chat.id}"


def should_answer_in_group(message: Message, bot_username: str) -> bool:
    if message.chat.type == "private":
        return True

    if message.reply_to_message:
        replied = message.reply_to_message.from_user
        if replied and replied.is_self:
            return True

    text = message.text or ""
    if bot_username and f"@{bot_username.lower()}" in text.lower():
        return True

    # Explicit /ask command is also accepted in groups.
    return text.startswith("/ask")


def clean_prompt(text: str, bot_username: str) -> str:
    text = text.strip()
    if text.startswith("/ask"):
        text = text[4:].strip()
    if bot_username:
        text = text.replace(f"@{bot_username}", "").strip()
    return text


async def get_ai_reply(key: str, prompt: str) -> str:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(list(history[key]))
    messages.append({"role": "user", "content": prompt})

    response = await ai.responses.create(
        model=AI_MODEL,
        input=messages
    )
    answer = (response.output_text or "").strip()
    if not answer:
        answer = "I couldn't generate a response. Please try again."
    history[key].append({"role": "user", "content": prompt})
    history[key].append({"role": "assistant", "content": answer})
    return answer


@app.on_message(filters.command("start") & filters.private)
async def start_command(client: Client, message: Message):
    first_name = message.from_user.first_name if message.from_user else "there"
    await message.reply_text(
        f"Hello {first_name}! 👋\n\n"
        f"I'm **{BOT_NAME}**, your AI assistant.\n"
        "Send me a message and I'll reply.\n\n"
        "Use /help to see all commands.",
        parse_mode=ParseMode.MARKDOWN
    )


@app.on_message(filters.command("help"))
async def help_command(client: Client, message: Message):
    await message.reply_text(
        "**AI Chatbot Commands**\n\n"
        "/start - Start the bot\n"
        "/help - Show this help message\n"
        "/ask `your question` - Ask the AI\n"
        "/clear - Clear your conversation history\n"
        "/about - About this bot\n\n"
        "In groups, mention the bot, reply to one of its messages, "
        "or use /ask to get an answer.",
        parse_mode=ParseMode.MARKDOWN
    )


@app.on_message(filters.command("about"))
async def about_command(client: Client, message: Message):
    await message.reply_text(
        f"**{BOT_NAME}**\n"
        "An AI-powered Telegram chatbot built with Python, Pyrogram and OpenAI.\n\n"
        f"Owner: {owner_text()}"
    )


@app.on_message(filters.command("clear"))
async def clear_command(client: Client, message: Message):
    history.pop(chat_key(message), None)
    await message.reply_text("🧹 Your conversation history has been cleared.")


async def answer_message(client: Client, message: Message, is_ask_command: bool = False):
    me = await client.get_me()
    username = me.username or ""

    if not should_answer_in_group(message, username):
        return

    prompt = clean_prompt(message.text or "", username) if is_ask_command else (message.text or "").strip()
    if not prompt:
        await message.reply_text("Please send a question after /ask.")
        return

    if len(prompt) > 12000:
        await message.reply_text("That message is too long. Please keep it under 12,000 characters.")
        return

    key = chat_key(message)
    status = await message.reply_text("💭 Thinking...")

    try:
        answer = await get_ai_reply(key, prompt)
        # Telegram text messages have a 4096-character limit.
        chunks = [answer[i:i + 4000] for i in range(0, len(answer), 4000)]
        await status.delete()
        for chunk in chunks:
            await message.reply_text(chunk, parse_mode=ParseMode.DISABLED)
    except Exception:
        log.exception("AI request failed")
        try:
            await status.edit_text(
                "Sorry, I couldn't get an AI response right now. "
                "Please try again in a moment."
            )
        except Exception:
            pass


@app.on_message(filters.command("ask"))
async def ask_command(client: Client, message: Message):
    await answer_message(client, message, is_ask_command=True)


@app.on_message(filters.text & ~filters.command(
    ["start", "help", "about", "clear", "ask"]
))
async def chat_handler(client: Client, message: Message):
    await answer_message(client, message)


if __name__ == "__main__":
    log.info("Starting %s...", BOT_NAME)

    try:
        asyncio.get_event_loop()
    except RuntimeError:
        asyncio.set_event_loop(asyncio.new_event_loop())

    app.run()
