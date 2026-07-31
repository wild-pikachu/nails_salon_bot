# Nail Salon Telegram Bot

This project provides a production-ready Telegram bot for a nail salon. It stores clients in a SQLite database, supports adding, listing, deleting, and editing clients, and sends a reminder 25 days after an appointment date.

## Features

- Add clients with `/add`
- List all saved clients with `/list`
- Delete a client with `/delete`
- Edit a client name or appointment date with `/edit`
- Validate user input and appointment dates
- Prevent duplicate reminders with a reminder flag
- Use APScheduler for daily reminder checks
- Ready for deployment on Render.com

## Project structure

- `bot.py` – entry point for the Telegram bot
- `handlers.py` – command and conversation handlers
- `database.py` – database access and persistence logic
- `models.py` – SQLAlchemy data model
- `scheduler.py` – daily reminder scheduler

## Setup

1. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and fill in the values:
   ```bash
   copy .env.example .env
   ```

3. Run the bot locally:
   ```bash
   python bot.py
   ```

## Environment variables

- `TELEGRAM_BOT_TOKEN` – your Telegram bot token
- `SALON_CHAT_ID` – the Telegram chat ID where reminders should be sent
- `DATABASE_URL` – optional database URL (defaults to SQLite)
- `REMINDER_OFFSET_DAYS` – default is `25`

## Render.com deployment

1. Push this repository to GitHub.
2. Create a new Web Service on Render using this repository.
3. Set the environment variables in Render.
4. Deploy the service.

The included `render.yaml` config will start the bot with `python bot.py`.
