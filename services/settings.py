"""
Сервис настроек бота — чтение и запись из БД.

Настройки хранятся как ключ-значение в таблице bot_settings.
Если значение не найдено в БД — берётся дефолт из config.py.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.database import async_session
from database.models import BotSettings

# Дефолтные значения (используются при первом запуске, пока БД пуста)
DEFAULTS: dict[str, str] = {
    # Прайс
    "price:Классический маникюр": "1500",
    "price:Гелевое покрытие": "2500",
    "price:Укрепление ногтей": "2000",
    "price:Дизайн (за 1 ноготь)": "200",
    "price:Снятие покрытия": "500",
    "price:Комплекс (маникюр + покрытие)": "3500",
    # Контакты
    "contact:phone": "+7 (999) 123-45-67",
    "contact:telegram": "@nails_studio",
    "contact:instagram": "@nails_studio_msk",
    # Адрес
    "address:main": "г. Москва, ул. Примерная, д. 42\nБизнес-центр «Красота», 2 этаж, каб. 205",
    # Режим работы
    "schedule:hours": "Ежедневно с 09:00 до 20:00",
    # Название салона
    "salon:name": "Nails Studio",
    # Приветствие
    "greeting:text": "Добро пожаловать! Выберите действие:",
}


async def get_setting(key: str) -> str:
    """Получить настройку по ключу. Если нет в БД — вернуть дефолт."""
    async with async_session() as session:
        result = await session.execute(
            select(BotSettings).where(BotSettings.key == key)
        )
        row = result.scalar_one_or_none()
        if row:
            return row.value
        return DEFAULTS.get(key, "")


async def set_setting(key: str, value: str) -> None:
    """Создать или обновить настройку."""
    async with async_session() as session:
        result = await session.execute(
            select(BotSettings).where(BotSettings.key == key)
        )
        row = result.scalar_one_or_none()
        if row:
            row.value = value
        else:
            session.add(BotSettings(key=key, value=value))
        await session.commit()


async def delete_setting(key: str) -> bool:
    """Удалить настройку. Возвращает True, если найдена."""
    async with async_session() as session:
        result = await session.execute(
            select(BotSettings).where(BotSettings.key == key)
        )
        row = result.scalar_one_or_none()
        if row is None:
            return False
        await session.delete(row)
        await session.commit()
        return True


async def get_all_prices() -> dict[str, int]:
    """Получить весь прайс-лист из БД (или дефолтный)."""
    prices: dict[str, int] = {}
    for key, default_val in DEFAULTS.items():
        if key.startswith("price:"):
            name = key.split(":", 1)[1]
            val = await get_setting(key)
            prices[name] = int(val) if val.isdigit() else int(default_val)
    return prices


async def get_contacts() -> dict[str, str]:
    """Получить все контакты."""
    return {
        "phone":     await get_setting("contact:phone"),
        "telegram":  await get_setting("contact:telegram"),
        "instagram": await get_setting("contact:instagram"),
    }


async def get_address() -> str:
    return await get_setting("address:main")


async def get_schedule() -> str:
    return await get_setting("schedule:hours")


async def get_greeting() -> str:
    return await get_setting("greeting:text")


async def get_salon_name() -> str:
    return await get_setting("salon:name")
