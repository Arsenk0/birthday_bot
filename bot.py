import asyncio
import logging

from aiogram import Bot, Dispatcher  # type: ignore
from aiogram.fsm.storage.memory import MemoryStorage  # type: ignore

from config import TELEGRAM_TOKEN, OWNER_ID  # type: ignore
from database import init_db, close_db  # type: ignore
from scheduler import setup_scheduler  # type: ignore
from handlers import start, birthday, gifts  # type: ignore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def on_startup(bot: Bot) -> None:
    """Дії при запуску бота."""
    await init_db()
    logger.info("База даних ініціалізована ✅")

    scheduler = setup_scheduler(bot)
    scheduler.start()
    logger.info("Планувальник запущено ✅")

    try:
        await bot.send_message(OWNER_ID, "🤖 Birthday Bot запущено! Введи /start")
    except Exception as e:
        logger.warning(f"Не вдалося надіслати стартове повідомлення: {e}")


async def on_shutdown(bot: Bot) -> None:
    await close_db()
    logger.info("Birthday Bot зупинено.")


async def main() -> None:
    bot = Bot(token=TELEGRAM_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # Реєструємо всі роутери
    dp.include_router(start.router)
    dp.include_router(birthday.router)
    dp.include_router(gifts.router)

    # Хуки запуску/зупинки
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    logger.info("Birthday Bot стартує...")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
