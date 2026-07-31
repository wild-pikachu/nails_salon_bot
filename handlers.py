from __future__ import annotations

import re
from datetime import datetime, date
from typing import Optional

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from database import add_client, delete_client, edit_client, get_client_by_identifier, list_clients, save_chat_id

ASK_NAME, ASK_DATE, SELECT_CLIENT, EDIT_FIELD, DELETE_CLIENT = range(5)


def validate_name(name: str) -> bool:
    """Ensure the name is present and reasonably short."""
    return bool(re.fullmatch(r"[A-Za-zÀ-ÖØ-öø-ÿ\- ']{2,100}", name.strip()))


def parse_date(value: str) -> date:
    """Parse a date in DD.MM.YYYY format."""
    return datetime.strptime(value.strip(), "%d.%m.%Y").date()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Store the current chat ID and welcome the user in Russian."""
    chat_id = update.effective_chat.id
    save_chat_id(chat_id)
    await update.message.reply_text(
        "Мала, я готова нагадувати тобі про клієнтів. Використовуй /add, щоб додати нового клієнта, /list, щоб переглянути всіх клієнтів, /edit, щоб змінити дані клієнта, або /delete, щоб видалити клієнта."
    )


async def add_client_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Start the add-client conversation."""
    await update.message.reply_text("Будь ласка, надішли ім'я клієнта.")
    return ASK_NAME


async def handle_add_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Capture the new client's name and ask for the appointment date."""
    name = update.message.text.strip()
    if not validate_name(name):
        await update.message.reply_text("Сонце, то не ім'я.. Хто воно? Надішли дійсне ім'я з 2–100 символами.")
        return ASK_NAME

    context.user_data["pending_name"] = name
    await update.message.reply_text("Тепер надішли дату запису у форматі DD.MM.YYYY.")
    return ASK_DATE


async def handle_add_date(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Validate the date and save the client."""
    try:
        appointment_date = parse_date(update.message.text)
    except ValueError:
        await update.message.reply_text("Киця, дата повинна бути у форматі DD.MM.YYYY. Будь ласка, спробуйте ще раз.")
        return ASK_DATE

    name = context.user_data.get("pending_name")
    if not name:
        await update.message.reply_text("Ім'я клієнта не було захоплено. Будь ласка, почни знову з /add.")
        return ConversationHandler.END

    add_client(name, appointment_date)
    await update.message.reply_text(
        f"Клієнт {name} збережений на {appointment_date.strftime('%d.%m.%Y')}."
    )
    context.user_data.clear()
    return ConversationHandler.END


async def list_clients_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Return all stored clients in a readable format."""
    clients = list_clients()
    if not clients:
        await update.message.reply_text("Немає збережених клієнтів.")
        return

    lines = [f"{client['id']}. {client['name']} — {client['appointment_date'].strftime('%d.%m.%Y')}" for client in clients]
    await update.message.reply_text("Збережені клієнти:\n" + "\n".join(lines))


async def delete_client_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Start the delete-client conversation."""
    await update.message.reply_text("Напиши ім'я клієнта якого треба відлупцювати або його ID.")
    return DELETE_CLIENT


async def handle_delete_client(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Delete the selected client."""
    identifier = update.message.text.strip()
    client = get_client_by_identifier(identifier)
    if not client:
        await update.message.reply_text("Клієнта, що відповідає критеріям, немає. Буся, спробуй ще раз..")
        return DELETE_CLIENT

    deleted = delete_client(client["id"])
    if deleted:
        await update.message.reply_text(f"Клієнт {client['name']} був видалений.")
    else:
        await update.message.reply_text("Помилка.. Спробуй ще раз..")
    context.user_data.clear()
    return ConversationHandler.END


async def edit_client_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Start the edit-client conversation."""
    await update.message.reply_text("Напиши ідентифікатор або ім'я клієнта, якого потрібно відредагувати.")
    return SELECT_CLIENT


async def handle_select_client(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Select the client to edit and ask for the change."""
    identifier = update.message.text.strip()
    client = get_client_by_identifier(identifier)
    if not client:
        await update.message.reply_text("Клієнта, що відповідає критеріям, немає. Буся, спробуй ще раз..")
        return SELECT_CLIENT

    context.user_data["edit_client_id"] = client["id"]
    await update.message.reply_text(
        "Надішли зміни в одному з цих форматів:\n"
        "name Нове Ім'я\n"
        "date DD.MM.YYYY"
    )
    return EDIT_FIELD


async def handle_edit_field(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Apply the requested update to the selected client."""
    client_id = context.user_data.get("edit_client_id")
    if not client_id:
        await update.message.reply_text("Шось пішло не так. Будь ласка, почни знову з /edit.")
        return ConversationHandler.END

    text = update.message.text.strip()
    if text.lower().startswith("name "):
        new_name = text[5:].strip()
        if not validate_name(new_name):
            await update.message.reply_text("Сонце, то не ім'я.. Хто воно? Надішли дійсне ім'я з 2–100 символами.")
            return EDIT_FIELD
        edit_client(int(client_id), name=new_name)
        await update.message.reply_text(f"Ім'я клієнта було змінено на {new_name}.")
    elif text.lower().startswith("date "):
        try:
            appointment_date = parse_date(text[5:].strip())
        except ValueError:
            await update.message.reply_text("Дата повинна бути у форматі DD.MM.YYYY.")
            return EDIT_FIELD
        edit_client(int(client_id), appointment_date=appointment_date)
        await update.message.reply_text("Дата призначення була оновлена.")
    else:
        await update.message.reply_text("Будь ласка, використовуй 'name Нове Ім'я' або 'date DD.MM.YYYY'.")
        return EDIT_FIELD

    context.user_data.clear()
    return ConversationHandler.END


async def cancel_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """End an active conversation."""
    await update.message.reply_text("Action cancelled.")
    context.user_data.clear()
    return ConversationHandler.END


def build_handlers() -> list:
    """Create and return all command and conversation handlers."""
    add_conversation = ConversationHandler(
        entry_points=[CommandHandler("add", add_client_command)],
        states={
            ASK_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_add_name)],
            ASK_DATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_add_date)],
        },
        fallbacks=[CommandHandler("cancel", cancel_conversation)],
    )

    delete_conversation = ConversationHandler(
        entry_points=[CommandHandler("delete", delete_client_command)],
        states={
            DELETE_CLIENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_delete_client)],
        },
        fallbacks=[CommandHandler("cancel", cancel_conversation)],
    )

    edit_conversation = ConversationHandler(
        entry_points=[CommandHandler("edit", edit_client_command)],
        states={
            SELECT_CLIENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_select_client)],
            EDIT_FIELD: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_edit_field)],
        },
        fallbacks=[CommandHandler("cancel", cancel_conversation)],
    )

    return [
        add_conversation,
        delete_conversation,
        edit_conversation,
        CommandHandler("start", start),
        CommandHandler("help", start),
        CommandHandler("list", list_clients_command),
    ]
