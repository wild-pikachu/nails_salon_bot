from __future__ import annotations

import asyncio
import logging
from datetime import date

from telegram.ext import Application

from database import get_clients_due_for_reminder, get_notification_chat_id, mark_reminder_sent


async def run_reminder_loop(application: Application) -> None:
    """Periodically check for due reminders every 24 hours."""
    while True:
        chat_id = get_notification_chat_id()
        if chat_id:
            today = date.today()
            clients = get_clients_due_for_reminder(today)
            for client in clients:
                await application.bot.send_message(
                    chat_id=int(chat_id),
                    text=(
                        f"Reminder: {client['name']} is due for a new set of nails "
                        f"today ({client['appointment_date'].strftime('%d.%m.%Y')})."
                    ),
                )
                mark_reminder_sent(client["id"])
        else:
            logging.warning("No reminder chat ID is configured yet. Use /start to register this chat.")

        await asyncio.sleep(24 * 60 * 60)
