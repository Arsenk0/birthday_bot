import os
import logging
from datetime import date
from typing import Optional, List, Dict, Any

import aiosqlite  # type: ignore

DB_PATH = os.getenv("DB_PATH", "birthdays.db")
logger = logging.getLogger(__name__)

_db: Optional[aiosqlite.Connection] = None


async def get_db() -> aiosqlite.Connection:
    """Повертає глобальне підключення до БД."""
    global _db
    if _db is None:
        _db = await aiosqlite.connect(DB_PATH)
        # Type narrowing for linting: _db is now definitely a connection
        if _db is not None:
            _db.row_factory = aiosqlite.Row
    return _db


async def close_db() -> None:
    """Закриває підключення до БД."""
    global _db
    if _db:
        await _db.close()
        _db = None


async def init_db() -> None:
    """Ініціалізація бази даних та створення таблиці."""
    db = await get_db()
    await db.execute("""
        CREATE TABLE IF NOT EXISTS birthdays (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            name TEXT NOT NULL,
            birth_date TEXT NOT NULL,
            relation TEXT NOT NULL,
            interests TEXT DEFAULT ''
        )
    """)
    await db.commit()


async def add_birthday(user_id: int, name: str, birth_date: str, relation: str, interests: str) -> None:
    """Додає новий запис про день народження. birth_date формат: 'MM-DD'"""
    db = await get_db()
    await db.execute(
        "INSERT INTO birthdays (user_id, name, birth_date, relation, interests) VALUES (?, ?, ?, ?, ?)",
        (user_id, name, birth_date, relation, interests),
    )
    await db.commit()


async def get_all(user_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Повертає всі записи (можна відфільтрувати по user_id)."""
    db = await get_db()
    if user_id:
        query = "SELECT * FROM birthdays WHERE user_id = ? ORDER BY birth_date"
        params = (user_id,)
    else:
        query = "SELECT * FROM birthdays ORDER BY birth_date"
        params = ()
    
    async with db.execute(query, params) as cursor:
        rows = await cursor.fetchall()
    return [dict(row) for row in rows]


async def get_by_id(birthday_id: int) -> Optional[Dict[str, Any]]:
    """Повертає запис за ID."""
    db = await get_db()
    async with db.execute("SELECT * FROM birthdays WHERE id = ?", (birthday_id,)) as cursor:
        row = await cursor.fetchone()
        return dict(row) if row else None


async def get_by_name(user_id: int, name: str) -> Optional[Dict[str, Any]]:
    """Повертає перший запис за ім'ям для конкретного користувача."""
    db = await get_db()
    async with db.execute(
        "SELECT * FROM birthdays WHERE user_id = ? AND LOWER(name) = LOWER(?)", (user_id, name)
    ) as cursor:
        row = await cursor.fetchone()
        return dict(row) if row else None


async def delete_birthday(birthday_id: int) -> bool:
    """Видаляє запис за ID. Повертає True якщо успішно."""
    db = await get_db()
    cursor = await db.execute("DELETE FROM birthdays WHERE id = ?", (birthday_id,))
    await db.commit()
    return cursor.rowcount > 0


async def update_birthday(birthday_id: int, **kwargs) -> bool:
    """Оновлює конкретні поля запису."""
    if not kwargs:
        return False
    
    db = await get_db()
    set_clause = ", ".join(f"{k} = ?" for k in kwargs.keys())
    values = tuple(kwargs.values()) + (birthday_id,)
    
    cursor = await db.execute(f"UPDATE birthdays SET {set_clause} WHERE id = ?", values)
    await db.commit()
    return cursor.rowcount > 0


async def get_upcoming(days: int) -> List[Dict[str, Any]]:
    """
    Повертає записи, у яких день народження рівно через `days` днів від сьогодні.
    days=0 означає "сьогодні".
    """
    today = date.today()
    # Фокусуємося лише на дні та місяці
    all_records = await get_all()
    result = []

    for record in all_records:
        try:
            month, day = map(int, record["birth_date"].split("-"))
            # Спробуємо поточний рік
            bday_this_year = date(today.year, month, day)
        except ValueError:
            # Обробка 29 лютого
            if month == 2 and day == 29:
                # В непровальні роки 29 лютого переносимо на 28 або 1 березня? 
                # Для простоти — 28 лютого у звичайні роки
                try:
                    bday_this_year = date(today.year, 2, 28)
                except ValueError: continue
            else: continue

        # Якщо день народження вже минув у цьому році — беремо наступний рік
        if bday_this_year < today:
            try:
                bday_this_year = date(today.year + 1, month, day)
            except ValueError:
                if month == 2 and day == 29:
                    bday_this_year = date(today.year + 1, 2, 28)
                else: continue

        delta = (bday_this_year - today).days
        if delta == days:
            record["days_left"] = delta
            record["bday_date"] = bday_this_year
            result.append(record)

    return result
