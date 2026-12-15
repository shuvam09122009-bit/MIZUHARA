# Telegram AI Chatbot

A Telegram AI chatbot built with Python, Pyrogram and the OpenAI API. Designed to run as a Render Background Worker.

## Features

- AI responses in private chats.
- In groups, responds when mentioned, when a user replies to one of its messages, or when `/ask` is used.
- `/start`, `/help`, `/ask`, `/clear`, and `/about` commands.
- Short-term conversation history in memory.
- Configurable AI model, bot name, owner and system prompt.

## 1. Create your Telegram bot

1. Open [@BotFather](https://t.me/BotFather) in Telegram.
2. Send `/newbot` and follow the instructions.
3. Copy the bot token.
4. Get `API_ID` and `API_HASH` from [my.telegram.org](https://my.telegram.org).

## 2. Get an OpenAI API key

Create an API key at [platform.openai.com/api-keys](https://platform.openai.com/api-keys).
API usage is billed separately from a ChatGPT subscription. Add billing/credits if your API account requires it.

## 3. Run locally (Windows / VS Code)

Install Python 3.10 or newer, then open this project folder in VS Code.

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `.env.example` to `.env`, then enter your real credentials in `.env`.

```powershell
python bot.py
```

If PowerShell blocks environment activation, run this once in that terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

## 4. Deploy on Render

1. Push this project to a private or public GitHub repository.
2. In Render, choose **New +** → **Blueprint** and connect the repository.
3. Render reads `render.yaml` and creates a **Background Worker**.
4. Add the secret values in the worker's Environment settings:
   - `API_ID`
   - `API_HASH`
   - `BOT_TOKEN`
   - `OPENAI_API_KEY`
5. Save and deploy. Check the Render logs for `Starting AI Assistant...`.

You can also create a Background Worker manually:
- Build command: `pip install -r requirements.txt`
- Start command: `python bot.py`
- Add the environment variables listed above.

This bot does not need an HTTP port because it uses Telegram's polling connection. Use a Background Worker, not a Render Web Service.

## Commands

- `/start` — welcome message
- `/help` — command list
- `/ask your question` — ask a question
- `/clear` — clear the current chat's temporary history
- `/about` — bot information

## Group setup

1. Add the bot to your group.
2. If you want it to read ordinary group messages, check the bot's privacy setting with BotFather (`/setprivacy`). This project only answers when mentioned, when replying to its message, or when `/ask` is used.
3. You do not need to give the bot administrator rights for normal replies.

## Important notes

- Never share or commit your `.env` file, bot token, Telegram API hash, or OpenAI API key.
- Conversation history is stored in RAM and is lost when the bot restarts. It is not a permanent database.
- Group conversations use shared temporary context for that group. Private chats have separate context.
- AI responses can be inaccurate; verify important information.
- OpenAI API usage may incur charges. Set usage limits in your OpenAI platform account.
