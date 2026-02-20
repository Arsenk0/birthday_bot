import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler  # type: ignore
from apscheduler.triggers.cron import CronTrigger  # type: ignore

import database  # type: ignore
from config import OWNER_ID  # type: ignore
from handlers.gifts import send_gift_prompt  # type: ignore

logger = logging.getLogger(__name__)


async def check_birthdays(bot) -> None:
    """Перевіряє дні народження та надсилає нагадування власнику."""
    # Нагадування за 7 днів
    week_ahead = await database.get_upcoming(days=7)
    for record in week_ahead:
        month, day = map(int, record["birth_date"].split("-"))
        recipient_id = record.get("user_id") or OWNER_ID
        try:
            await bot.send_message(
                recipient_id,
                f"🔔 *Нагадування!*\n\n"
                f"До дня народження *{record['name']}* ({record['relation']}) "
                f"залишився рівно *1 тиждень* ({day:02d}.{month:02d}) 🎂\n\n"
                f"Час подумати про подарунок!",
                parse_mode="Markdown",
            )
            # Пропонуємо підібрати подарунок
            await send_gift_prompt(bot, recipient_id, record)
        except Exception as e:
            logger.error(f"Помилка надсилання нагадування (7 днів) для {record['name']} (UID: {recipient_id}): {e}")

    # Нагадування в день народження
    today_bdays = await database.get_upcoming(days=0)
    for record in today_bdays:
        month, day = map(int, record["birth_date"].split("-"))
        recipient_id = record.get("user_id") or OWNER_ID
        try:
            await bot.send_message(
                recipient_id,
                f"🥳 *Сьогодні день народження!*\n\n"
                f"Не забудь привітати *{record['name']}* ({record['relation']})! 🎉\n\n"
                f"Бажаємо йому/їй всього найкращого! 🎂",
                parse_mode="Markdown",
            )
        except Exception as e:
            logger.error(f"Помилка надсилання нагадування (сьогодні) для {record['name']} (UID: {recipient_id}): {e}")


def setup_scheduler(bot) -> AsyncIOScheduler:
    """Ініціалізує та повертає планувальник."""
    scheduler = AsyncIOScheduler(timezone="Europe/Kyiv")
    scheduler.add_job(
        check_birthdays,
        trigger=CronTrigger(hour=8, minute=0),
        args=[bot],
        id="birthday_check",
        replace_existing=True,
    )
    logger.info("Планувальник налаштовано: щодня о 08:00 (Europe/Kyiv)")
    return scheduler
