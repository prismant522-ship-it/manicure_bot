"""
Модели базы данных (SQLAlchemy ORM).

Содержит три модели:
- BotSettings — настройки бота (прайс, контакты, адрес) — редактируются админом
- Booking     — запись клиента на услугу
- Client      — информация о клиенте (Telegram user)
"""

from datetime import datetime, date, time

from sqlalchemy import (
    Column, Integer, BigInteger, String, Text,
    Date, Time, DateTime, Enum as SAEnum,
    ForeignKey, func,
)
from sqlalchemy.orm import DeclarativeBase, relationship
import enum


class Base(DeclarativeBase):
    """Базовый класс для всех ORM-моделей."""
    pass


class BookingStatus(str, enum.Enum):
    """Статусы записи."""
    PENDING   = "pending"     # ожидает подтверждения
    CONFIRMED = "confirmed"   # подтверждена
    CANCELLED = "cancelled"   # отменена
    COMPLETED = "completed"   # выполнена


class BotSettings(Base):
    """Настройки бота — хранятся в БД и редактируются админом."""
    __tablename__ = "bot_settings"

    key:   str = Column(String(64), primary_key=True)   # например "price:Классический маникюр"
    value: str = Column(Text, nullable=False)             # например "1500"


class Client(Base):
    """Клиент — привязан к Telegram-пользователю."""
    __tablename__ = "clients"

    id:        int = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id: int = Column(BigInteger, unique=True, nullable=False, index=True)
    username:  str | None = Column(String(128), nullable=True)
    full_name: str | None = Column(String(256), nullable=True)

    # Связь «один ко многим» — у клиента может быть много записей
    bookings = relationship("Booking", back_populates="client", lazy="selectin")


class Booking(Base):
    """Запись клиента на услугу."""
    __tablename__ = "bookings"

    id:         int = Column(Integer, primary_key=True, autoincrement=True)
    client_id:  int = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    service:    str = Column(String(128), nullable=False)
    price:      int = Column(Integer, nullable=False)
    booking_date: date = Column(Date, nullable=False)
    booking_time: time = Column(Time, nullable=False)
    phone:      str = Column(String(32), nullable=False)
    comment:    str | None = Column(Text, nullable=True)
    status:     str = Column(
        SAEnum(BookingStatus, values_callable=lambda obj: [e.value for e in obj]),
        default=BookingStatus.CONFIRMED.value,
        nullable=False,
    )
    created_at: datetime = Column(DateTime, server_default=func.now())

    client = relationship("Client", back_populates="bookings", lazy="selectin")
