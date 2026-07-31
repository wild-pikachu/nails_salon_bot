from __future__ import annotations

import os
import sqlite3
from datetime import date, datetime, timedelta
from typing import Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "nail_salon.db")
DB_URL = DB_PATH

def get_connection() -> sqlite3.Connection:
    """Create a sqlite3 connection for the local database."""
    conn = sqlite3.connect(DB_URL)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the tables used by the bot if they do not exist yet."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                appointment_date TEXT NOT NULL,
                reminder_sent INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER UNIQUE NOT NULL
            )
            """
        )
        conn.commit()


def add_client(name: str, appointment_date: date) -> dict[str, object]:
    """Create and store a new client record."""
    created_at = datetime.utcnow().isoformat()
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO clients (name, appointment_date, reminder_sent, created_at) VALUES (?, ?, ?, ?)",
            (name, appointment_date.strftime("%Y-%m-%d"), 0, created_at),
        )
        conn.commit()
        return {
            "id": cursor.lastrowid,
            "name": name,
            "appointment_date": appointment_date,
            "reminder_sent": False,
            "created_at": created_at,
        }


def list_clients() -> list[dict[str, object]]:
    """Return all clients sorted by appointment date."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, name, appointment_date, reminder_sent, created_at FROM clients ORDER BY appointment_date ASC, name ASC"
        ).fetchall()

    return [
        {
            "id": row["id"],
            "name": row["name"],
            "appointment_date": date.fromisoformat(row["appointment_date"]),
            "reminder_sent": bool(row["reminder_sent"]),
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def get_client_by_identifier(identifier: str) -> Optional[dict[str, object]]:
    """Find a client by ID or case-insensitive name."""
    with get_connection() as conn:
        if identifier.isdigit():
            row = conn.execute(
                "SELECT id, name, appointment_date, reminder_sent, created_at FROM clients WHERE id = ?",
                (int(identifier),),
            ).fetchone()
            if row:
                return _row_to_client(row)

        normalized = identifier.strip().lower()
        row = conn.execute(
            "SELECT id, name, appointment_date, reminder_sent, created_at FROM clients WHERE lower(name) LIKE ? LIMIT 1",
            (f"%{normalized}%",),
        ).fetchone()
        return _row_to_client(row) if row else None


def delete_client(client_id: int) -> bool:
    """Delete a client record by ID."""
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))
        conn.commit()
        return cursor.rowcount > 0


def edit_client(client_id: int, *, name: Optional[str] = None, appointment_date: Optional[date] = None) -> Optional[dict[str, object]]:
    """Update a client's name and/or appointment date."""
    with get_connection() as conn:
        if name is not None:
            conn.execute("UPDATE clients SET name = ? WHERE id = ?", (name, client_id))
        if appointment_date is not None:
            conn.execute(
                "UPDATE clients SET appointment_date = ?, reminder_sent = 0 WHERE id = ?",
                (appointment_date.strftime("%Y-%m-%d"), client_id),
            )
        conn.commit()

        row = conn.execute(
            "SELECT id, name, appointment_date, reminder_sent, created_at FROM clients WHERE id = ?",
            (client_id,),
        ).fetchone()
        return _row_to_client(row) if row else None


def mark_reminder_sent(client_id: int) -> None:
    """Mark a client as having received a reminder."""
    with get_connection() as conn:
        conn.execute("UPDATE clients SET reminder_sent = 1 WHERE id = ?", (client_id,))
        conn.commit()


def save_chat_id(chat_id: int) -> None:
    """Store the chat ID for future reminders without creating duplicates."""
    with get_connection() as conn:
        conn.execute("INSERT OR REPLACE INTO chat_settings (id, chat_id) VALUES ((SELECT id FROM chat_settings LIMIT 1), ?)", (chat_id,))
        conn.commit()


def get_saved_chat_id() -> Optional[int]:
    """Return the saved reminder chat ID, if one exists."""
    with get_connection() as conn:
        row = conn.execute("SELECT chat_id FROM chat_settings ORDER BY id LIMIT 1").fetchone()
        return int(row["chat_id"]) if row else None


def get_notification_chat_id() -> Optional[int]:
    """Return the reminder chat ID from the database or environment fallback."""
    saved_chat_id = get_saved_chat_id()
    if saved_chat_id is not None:
        return saved_chat_id

    env_chat_id = os.getenv("SALON_CHAT_ID")
    return int(env_chat_id) if env_chat_id else None


def get_clients_due_for_reminder(today: date) -> list[dict[str, object]]:
    """Return clients whose reminder date is today and reminders have not been sent."""
    reminder_offset_days = int(os.getenv("REMINDER_OFFSET_DAYS", "25"))
    reminder_date = today - timedelta(days=reminder_offset_days)
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, name, appointment_date, reminder_sent, created_at FROM clients WHERE appointment_date = ? AND reminder_sent = 0",
            (reminder_date.strftime("%Y-%m-%d"),),
        ).fetchall()

    return [_row_to_client(row) for row in rows]


def _row_to_client(row: sqlite3.Row) -> dict[str, object]:
    """Convert a sqlite row into a dictionary used by the rest of the bot."""
    return {
        "id": row["id"],
        "name": row["name"],
        "appointment_date": date.fromisoformat(row["appointment_date"]),
        "reminder_sent": bool(row["reminder_sent"]),
        "created_at": row["created_at"],
    }
