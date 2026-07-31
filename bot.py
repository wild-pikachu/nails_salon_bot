from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from telegram.ext import ApplicationBuilder

from database import init_db
from handlers import build_handlers
from scheduler import run_reminder_loop

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


async def post_init(application):
    asyncio.create_task(run_reminder_loop(application))


def main() -> None:
    """Initialize the bot and start it."""
    load_dotenv(dotenv_path=Path(__file__).with_name(".env"))

    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN must be set in the environment.")

    init_db()

    application = (
        ApplicationBuilder()
        .token(bot_token)
        .post_init(post_init)
        .build()
    )

    for handler in build_handlers():
        application.add_handler(handler)

    logging.info("Telegram bot started successfully.")

    application.run_polling(
        allowed_updates=["message", "callback_query"]
    )


if __name__ == "__main__":
    main()