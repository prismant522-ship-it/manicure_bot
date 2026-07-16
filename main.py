"""
Точка входа — инициализация бота, роутеров, БД и запуск polling.
"""

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties

from config import settings
from database.database import init_db
from handlers import user, admin


def setup_logging() -> None:
    """Настройка логирования: INFO в консоль, DEBUG в файл."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("bot.log", encoding="utf-8"),
        ],
    )
    # Снизим шум от сторонних библиотек
    logging.getLogger("aiogram").setLevel(logging.WARNING)
    logging.getLogger("aiosqlite").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


async def main() -> None:
    """Главная корутина — настройка и запуск бота."""
    setup_logging()
    logger = logging.getLogger(__name__)

    # Проверяем, что токен задан
    if not settings.bot_token:
        logger.critical("BOT_TOKEN не задан! Создайте файл .env и укажите токен.")
        return

    # Инициализируем БД
    await init_db()
    logger.info("База данных инициализирована")

    # Создаём бота с красивым дефолтным parse_mode
    # Если задан прокси — пробрасываем его в aiohttp
    proxy_url = settings.proxy
    if proxy_url:
        from aiogram.client.session.aiohttp import AiohttpSession
        session = AiohttpSession(proxy=proxy_url)
        bot = Bot(
            token=settings.bot_token,
            default=DefaultBotProperties(parse_mode="HTML"),
            session=session,
        )
        logger.info("Используется прокси: %s", proxy_url)
    else:
        bot = Bot(
            token=settings.bot_token,
            default=DefaultBotProperties(parse_mode="HTML"),
        )

    # Создаём диспетчер и подключаем роутеры
    dp = Dispatcher()

    # Порядок подключения важен: admin-роутер first, чтобы /admin
    # не перехватывался пользовательским роутером
    dp.include_router(admin.router)
    dp.include_router(user.router)

    logger.info("Бот запускается... (Ctrl+C для остановки)")

    try:
        # Удаляем вебхук (если был) и запускаем long polling
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info("Бот остановлен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен.")
