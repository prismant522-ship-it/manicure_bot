"""
Инициализация и управление подключением к SQLite через SQLAlchemy.

Предоставляет:
- async_session — фабрика сессий для запросов
- init_db()     — создание таблиц при старте
"""

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from config import settings
from database.models import Base


# Асинхронный движок (SQLite + aiosqlite)
engine = create_async_engine(settings.database_url, echo=False)

# Фабрика сессий — каждый запрос получает свою сессию
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db() -> None:
    """Создать все таблицы, если их ещё нет."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
