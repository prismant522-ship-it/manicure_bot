"""
Хендлеры пользователей — главное меню, запись, просмотр записей, информация.
"""

import logging
from datetime import date, time

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from config import settings
from states.booking import BookingSG
from keyboards.reply import main_menu_kb, confirm_kb, skip_kb
from keyboards.inline import services_kb, dates_kb, time_slots_kb, confirm_inline_kb
from services import booking as svc
from services import settings as ssettings
from database.models import BookingStatus

logger = logging.getLogger(__name__)
router = Router()


# ─── Навигация ──────────────────────────────────────────────────────

@router.message(F.text == "🏠 В главное меню")
@router.message(F.text == "/start")
async def cmd_start(message: Message, state: FSMContext) -> None:
    """Показать главное меню."""
    await state.clear()
    from keyboards.reply import admin_menu_kb
    if message.from_user.id in settings.admin_ids:
        kb = admin_menu_kb()
        text = "🛡 <b>Админ-панель</b>\n\nВыберите действие:"
    else:
        kb = main_menu_kb()
        greeting = await ssettings.get_greeting()
        salon = await ssettings.get_salon_name()
        text = f"💅 <b>{salon}</b>\n\n{greeting}"
    await message.answer(text, reply_markup=kb, parse_mode="HTML")


# ─── Информационные блоки ──────────────────────────────────────────

@router.message(F.text == "💲 Прайс")
async def show_price(message: Message) -> None:
    """Показать прайс-лист из БД."""
    prices = await ssettings.get_all_prices()
    lines = ["💎 <b>Прайс-лист салона</b>\n"]
    for name, price in prices.items():
        lines.append(f"  • {name} — <b>{price} ₽</b>")
    lines.append("\n📞 Для записи нажмите «💅 Записаться»")
    await message.answer("\n".join(lines), parse_mode="HTML")


@router.message(F.text == "📞 Связаться")
async def show_contacts(message: Message) -> None:
    """Показать контактные данные из БД."""
    c = await ssettings.get_contacts()
    addr = await ssettings.get_address()
    sched = await ssettings.get_schedule()
    await message.answer(
        "📞 <b>Контакты</b>\n\n"
        f"Телефон: {c['phone']}\n"
        f"Telegram: {c['telegram']}\n"
        f"Instagram: {c['instagram']}\n\n"
        f"📍 {addr}\n"
        f"🕐 {sched}",
        parse_mode="HTML",
    )


@router.message(F.text == "❓ Вопросы")
async def show_faq(message: Message) -> None:
    """Часто задаваемые вопросы."""
    await message.answer(
        "❓ <b>Часто задаваемые вопросы</b>\n\n"
        "<b>1. Нужно ли записываться заранее?</b>\n"
        "Да, запись рекомендована. Можно прийти по записи — мы постараемся принять.\n\n"
        "<b>2. Как отменить запись?</b>\n"
        "Напишите нам в Telegram или позвоните не менее чем за 2 часа.\n\n"
        "<b>3. Есть ли скидки?</b>\n"
        "При записи на комплекс — скидка 10%. Действуют акции — спрашивайте!\n\n"
        "<b>4. Как долго длится маникюр?</b>\n"
        "Классический — ~1 час, покрытие — ~1.5 часа, комплекс — ~2.5 часа.",
        parse_mode="HTML",
    )


# ─── Запись (FSM) ──────────────────────────────────────────────────

@router.message(F.text == "💅 Записаться")
async def booking_start(message: Message, state: FSMContext) -> None:
    """Начало процесса записи — запрос имени."""
    await state.set_state(BookingSG.name)
    await message.answer(
        "📝 <b>Оформление записи</b>\n\n"
        "Как вас зовут? (имя для записи)",
        reply_markup=skip_kb(),
        parse_mode="HTML",
    )


@router.message(BookingSG.name, F.text)
async def booking_name(message: Message, state: FSMContext) -> None:
    """Получено имя → запрос телефона."""
    if message.text == "🏠 В главное меню":
        await cmd_start(message, state)
        return
    name = message.text.strip()
    if name == "⏭ Пропустить":
        name = message.from_user.full_name or "Клиент"
    await state.update_data(name=name)
    await state.set_state(BookingSG.phone)
    await message.answer(
        f"Отлично, <b>{name}</b>! 👋\n\n"
        "Укажите ваш номер телефона:",
        reply_markup=skip_kb(),
        parse_mode="HTML",
    )


@router.message(BookingSG.phone, F.text)
async def booking_phone(message: Message, state: FSMContext) -> None:
    """Получен телефон → выбор услуги."""
    if message.text == "🏠 В главное меню":
        await cmd_start(message, state)
        return
    phone = message.text.strip()
    if phone == "⏭ Пропустить":
        await message.answer("⚠️ Телефон обязателен для записи. Укажите номер:")
        return
    await state.update_data(phone=phone)
    await state.set_state(BookingSG.service)
    prices = await ssettings.get_all_prices()
    await message.answer(
        "💅 <b>Выберите услугу:</b>",
        reply_markup=services_kb(prices),
        parse_mode="HTML",
    )


@router.callback_query(BookingSG.service, F.data.startswith("service:"))
async def booking_service(callback: CallbackQuery, state: FSMContext) -> None:
    """Услуга выбрана → выбор даты."""
    service_name = callback.data.split(":", 1)[1]
    prices = await ssettings.get_all_prices()
    price = prices.get(service_name, 0)
    await state.update_data(service=service_name, price=price)
    await state.set_state(BookingSG.date)
    await callback.message.edit_text(
        f"✅ Услуга: <b>{service_name}</b> — {price} ₽\n\n"
        "📅 Выберите удобную дату:",
        reply_markup=dates_kb(svc.generate_free_dates()),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(BookingSG.date, F.data.startswith("date:"))
async def booking_date(callback: CallbackQuery, state: FSMContext) -> None:
    """Дата выбрана → выбор времени."""
    date_str = callback.data.split(":", 1)[1]
    parsed = svc.parse_date(date_str)
    if parsed is None:
        await callback.answer("❌ Некорректная дата", show_alert=True)
        return

    # Убираем прошедшие слоты если выбран сегодняшний день
    booked = await svc.get_booked_times(parsed)
    all_slots = svc.generate_time_slots(parsed)
    free_slots = [s for s in all_slots if _parse_slot_time(s) not in booked]

    if not free_slots:
        await callback.answer("😢 На эту дату нет свободных слотов", show_alert=True)
        return

    await state.update_data(date=date_str)
    await state.set_state(BookingSG.time)
    await callback.message.edit_text(
        f"📅 Дата: <b>{date_str}</b>\n\n"
        "🕐 Выберите удобное время:",
        reply_markup=time_slots_kb(free_slots),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(BookingSG.time, F.data.startswith("time:"))
async def booking_time(callback: CallbackQuery, state: FSMContext) -> None:
    """Время выбрано → запрос комментария."""
    time_str = callback.data.split(":", 1)[1]
    await state.update_data(time=time_str)
    await state.set_state(BookingSG.comment)
    await callback.message.edit_text(
        f"🕐 Время: <b>{time_str}</b>\n\n"
        "💬 Добавьте комментарий (или нажмите «Пропустить»):",
        parse_mode="HTML",
    )
    # Показываем reply-кнопку «Пропустить»
    await callback.message.answer("Выберите действие:", reply_markup=skip_kb())
    await callback.answer()


@router.message(BookingSG.comment, F.text)
async def booking_comment(message: Message, state: FSMContext) -> None:
    """Комментарий получен → показать итог."""
    if message.text == "🏠 В главное меню":
        await cmd_start(message, state)
        return
    comment = message.text.strip() if message.text.strip() != "⏭ Пропустить" else None
    await state.update_data(comment=comment)
    data = await state.get_data()

    # Формируем сводку
    summary = (
        "📋 <b>Проверьте данные записи:</b>\n\n"
        f"👤 Имя: <b>{data['name']}</b>\n"
        f"📞 Телефон: <b>{data['phone']}</b>\n"
        f"💅 Услуга: <b>{data['service']}</b> — {data['price']} ₽\n"
        f"📅 Дата: <b>{data['date']}</b>\n"
        f"🕐 Время: <b>{data['time']}</b>\n"
    )
    if comment:
        summary += f"💬 Комментарий: {comment}\n"
    summary += "\nВсё верно?"

    await state.set_state(BookingSG.confirm)
    await message.answer(summary, reply_markup=confirm_kb(), parse_mode="HTML")


@router.message(BookingSG.confirm, F.text == "✅ Да, подтверждаю")
async def booking_confirm(message: Message, state: FSMContext, bot: Bot) -> None:
    """Запись подтверждена — сохраняем в БД, уведомляем клиента и админа."""
    data = await state.get_data()
    user = message.from_user

    # Создаём клиента и запись
    client = await svc.get_or_create_client(
        telegram_id=user.id,
        username=user.username,
        full_name=user.full_name,
    )

    booking = await svc.create_booking(
        client_id=client.id,
        phone=data["phone"],
        service=data["service"],
        price=data["price"],
        booking_date=svc.parse_date(data["date"]),
        booking_time=_parse_slot_time(data["time"]),
        comment=data.get("comment"),
    )

    await state.clear()

    # Уведомление клиенту
    await message.answer(
        "🎉 <b>Запись успешно создана!</b>\n\n"
        f"Номер вашей записи: <b>#{booking.id}</b>\n"
        f"Ждём вас {data['date']} в {data['time']}.\n\n"
        "До встречи! 💅",
        reply_markup=main_menu_kb(),
        parse_mode="HTML",
    )

    # Уведомление админу
    admin_text = (
        "🔔 <b>Новая запись!</b>\n\n"
        f"🆔 #{booking.id}\n"
        f"👤 {data['name']} (@{user.username or 'нет'})\n"
        f"📞 {data['phone']}\n"
        f"💅 {data['service']} — {data['price']} ₽\n"
        f"📅 {data['date']} в {data['time']}\n"
    )
    if data.get("comment"):
        admin_text += f"💬 {data['comment']}\n"

    try:
        admin_id = next(iter(settings.admin_ids))
        await bot.send_message(admin_id, admin_text, parse_mode="HTML")
    except Exception:
        logger.warning("Не удалось отправить уведомление админу")


@router.message(BookingSG.confirm, F.text == "❌ Отмена")
async def booking_cancel(message: Message, state: FSMContext) -> None:
    """Пользователь отменил запись."""
    await state.clear()
    await message.answer(
        "Запись отменена. Вы вернулись в главное меню.",
        reply_markup=main_menu_kb(),
    )


# ─── Мои записи ─────────────────────────────────────────────────────

@router.message(F.text == "📅 Мои записи")
async def my_bookings(message: Message) -> None:
    """Показать активные записи клиента."""
    bookings = await svc.get_user_bookings(message.from_user.id)
    if not bookings:
        await message.answer(
            "📭 У вас пока нет активных записей.\n\n"
            "Нажмите «💅 Записаться», чтобы записаться!",
            reply_markup=main_menu_kb(),
        )
        return

    status_emoji = {
        BookingStatus.CONFIRMED.value: "✅",
        BookingStatus.PENDING.value:   "⏳",
        BookingStatus.COMPLETED.value: "✔️",
    }
    lines = ["📅 <b>Ваши записи:</b>\n"]
    for b in bookings:
        emoji = status_emoji.get(b.status, "❓")
        lines.append(
            f"{emoji} <b>#{b.id}</b> | {b.service}\n"
            f"   📅 {b.booking_date.strftime('%d.%m.%Y')} в {b.booking_time.strftime('%H:%M')}\n"
        )
    await message.answer("\n".join(lines), reply_markup=main_menu_kb(), parse_mode="HTML")


# ─── Вспомогательные функции ────────────────────────────────────────

def _parse_slot_time(slot: str) -> time:
    """Преобразовать строку слота 'HH:00' → time object."""
    hour, minute = map(int, slot.split(":"))
    return time(hour=hour, minute=minute)
