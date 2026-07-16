"""
Конфигурация бота.

Загружает переменные окружения из .env файла
и предоставляет доступ к настройкам через объект settings.
"""

from pathlib import Path
from dataclasses import dataclass, field

from dotenv import load_dotenv
import os

# Ищем .env рядом с этим файлом
_env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(_env_path)


def _int(key: str, default: int = 0) -> int:
    """Безопасно достать int из env, иначе вернуть default."""
    val = os.getenv(key)
    return int(val) if val and val.isdigit() else default


def _int_set(key: str) -> set[int]:
    """Достать множество ID из env (через запятую)."""
    val = os.getenv(key, "")
    return {int(x.strip()) for x in val.split(",") if x.strip().isdigit()}


@dataclass(frozen=True)
class Settings:
    """Неизменяемый контейнер настроек — единственная точка доступа к env."""

    bot_token: str = os.getenv("BOT_TOKEN", "")
    admin_ids: set[int] = field(default_factory=lambda: _int_set("ADMIN_ID"))
    database_url: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///manicure.db")
    proxy: str | None = os.getenv("PROXY")  # например socks5://user:pass@host:port

    # Базовые часы работы салона (для генерации слотов)
    work_start: int = 9   # начало рабочего дня
    work_end: int = 20    # конец рабочего дня

    # Прайс-лист
    services: dict[str, int] = field(default_factory=lambda: {
        "Классический маникюр": 1500,
        "Гелевое покрытие": 2500,
        "Укрепление ногтей": 2000,
        "Дизайн (за 1 ноготь)": 200,
        "Снятие покрытия": 500,
        "Комплекс (маникюр + покрытие)": 3500,
    })


settings = Settings()
