"""
Сервисный слой — вся бизнес-логика по работе с записями и клиентами.

Вынесен из хендлеров для разделения ответственности (чистая архитектура).
"""

from datetime import date, time, timedelta, datetime

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.database import async_session
from database.models import Client, Booking, BookingStatus
from config import settings


# ─── Клиенты ────────────────────────────────────────────────────────

async def get_or_create_client(
    telegram_id: int,
    username: str | None,
    full_name: str | None,
) -> Client:
    """Найти клиента по Telegram ID или создать нового."""
    async with async_session() as session:
        result = await session.execute(
            select(Client).where(Client.telegram_id == telegram_id)
        )
        client = result.scalar_one_or_none()

        if client is None:
            client = Client(
                telegram_id=telegram_id,
                username=username,
                full_name=full_name,
            )
            session.add(client)
            await session.commit()
            await session.refresh(client)
        else:
            # Обновляем username / full_name, если изменились
            changed = False
            if client.username != username:
                client.username = username
                changed = True
            if client.full_name != full_name:
                client.full_name = full_name
                changed = True
            if changed:
                await session.commit()

        return client


async def get_client_by_tg(telegram_id: int) -> Client | None:
    """Получить клиента по Telegram ID."""
    async with async_session() as session:
        result = await session.execute(
            select(Client).where(Client.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()


# ─── Записи ─────────────────────────────────────────────────────────

async def create_booking(
    client_id: int,
    phone: str,
    service: str,
    price: int,
    booking_date: date,
    booking_time: time,
    comment: str | None,
) -> Booking:
    """Сохранить новую запись в БД."""
    async with async_session() as session:
        booking = Booking(
            client_id=client_id,
            phone=phone,
            service=service,
            price=price,
            booking_date=booking_date,
            booking_time=booking_time,
            comment=comment,
            status=BookingStatus.CONFIRMED.value,
        )
        session.add(booking)
        await session.commit()
        await session.refresh(booking)
        return booking


async def get_user_bookings(telegram_id: int) -> list[Booking]:
    """Вернуть все активные (не отменённые) записи клиента, отсортированные по дате."""
    async with async_session() as session:
        client = await session.execute(
            select(Client).where(Client.telegram_id == telegram_id)
        )
        client_obj = client.scalar_one_or_none()
        if client_obj is None:
            return []

        result = await session.execute(
            select(Booking)
            .where(
                Booking.client_id == client_obj.id,
                Booking.status != BookingStatus.CANCELLED.value,
            )
            .order_by(Booking.booking_date, Booking.booking_time)
        )
        return list(result.scalars().all())


async def get_all_bookings() -> list[Booking]:
    """Все записи (для админки)."""
    async with async_session() as session:
        result = await session.execute(
            select(Booking).order_by(Booking.booking_date.desc(), Booking.booking_time.desc())
        )
        return list(result.scalars().all())


async def get_bookings_by_date(target_date: date) -> list[Booking]:
    """Записи за конкретную дату."""
    async with async_session() as session:
        result = await session.execute(
            select(Booking)
            .where(Booking.booking_date == target_date)
            .order_by(Booking.booking_time)
        )
        return list(result.scalars().all())


async def delete_booking(booking_id: int) -> bool:
    """Удалить запись по ID. Возвращает True, если найдена."""
    async with async_session() as session:
        result = await session.execute(
            select(Booking).where(Booking.id == booking_id)
        )
        booking = result.scalar_one_or_none()
        if booking is None:
            return False
        await session.delete(booking)
        await session.commit()
        return True


async def update_booking_status(booking_id: int, new_status: BookingStatus) -> bool:
    """Обновить статус записи. Возвращает True, если найдена."""
    async with async_session() as session:
        result = await session.execute(
            select(Booking).where(Booking.id == booking_id)
        )
        booking = result.scalar_one_or_none()
        if booking is None:
            return False
        booking.status = new_status.value
        await session.commit()
        return True


# ─── Утилиты для расписания ─────────────────────────────────────────

async def get_booked_times(target_date: date) -> list[time]:
    """Вернуть список занятых времён на указанную дату."""
    async with async_session() as session:
        result = await session.execute(
            select(Booking.booking_time)
            .where(
                Booking.booking_date == target_date,
                Booking.status != BookingStatus.CANCELLED.value,
            )
        )
        return [t for (t,) in result.all()]


def generate_time_slots(target_date: date) -> list[str]:
    """
    Сгенерировать все доступные слоты (например, с 09:00 до 19:00).
    Каждый слот — 1 час.
    """
    slots: list[str] = []
    for hour in range(settings.work_start, settings.work_end):
        slots.append(f"{hour:02d}:00")
    return slots


def generate_free_dates(count: int = 7) -> list[str]:
    """Вернуть список ближайших дат (сегодня + count дней) в формате DD.MM.YYYY."""
    today = date.today()
    return [(today + timedelta(days=i)).strftime("%d.%m.%Y") for i in range(count + 1)]


def parse_date(date_str: str) -> date | None:
    """Парсинг строки даты DD.MM.YYYY → date."""
    try:
        return datetime.strptime(date_str, "%d.%m.%Y").date()
    except ValueError:
        return None


# ─── Рассылка ───────────────────────────────────────────────────────

async def get_all_client_ids() -> list[int]:
    """Вернуть все Telegram ID активных клиентов (для рассылки)."""
    async with async_session() as session:
        result = await session.execute(select(Client.telegram_id))
        return [row[0] for row in result.all()]
