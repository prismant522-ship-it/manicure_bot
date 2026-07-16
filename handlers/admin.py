"""
Админ-хендлеры — просмотр записей, удаление, смена статуса, рассылка.

Доступ разрешён только пользователю с ADMIN_ID из .env.
"""

import logging

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from config import settings
from states.booking import AdminSG
from keyboards.reply import admin_menu_kb, main_menu_kb, back_kb
from keyboards.inline import (
    settings_categories_kb, settings_prices_kb,
    settings_contacts_kb, settings_simple_kb,
)
from services import booking as svc
from services import settings as ssettings
from database.models import BookingStatus
from services.booking import parse_date

logger = logging.getLogger(__name__)
router = Router()


def _is_admin(user_id: int) -> bool:
    """Проверка: является ли пользователь администратором."""
    return user_id in settings.admin_ids


# ─── Вход в админ-панель ───────────────────────────────────────────

@router.message(F.text == "/admin")
async def cmd_admin(message: Message, state: FSMContext) -> None:
    """Открыть админ-панель."""
    if not _is_admin(message.from_user.id):
        await message.answer("⛔ У вас нет доступа к админ-панели.")
        return
    await state.clear()
    await message.answer(
        "🛡 <b>Админ-панель</b>\n\nВыберите действие:",
        reply_markup=admin_menu_kb(),
        parse_mode="HTML",
    )


# ─── Все записи ─────────────────────────────────────────────────────

@router.message(F.text == "📋 Все записи")
async def list_all_bookings(message: Message) -> None:
    """Показать все записи (админ)."""
    if not _is_admin(message.from_user.id):
        return

    bookings = await svc.get_all_bookings()
    if not bookings:
        await message.answer("📭 Записей пока нет.", reply_markup=admin_menu_kb())
        return

    status_emoji = {
        BookingStatus.CONFIRMED.value: "✅",
        BookingStatus.PENDING.value:   "⏳",
        BookingStatus.CANCELLED.value: "❌",
        BookingStatus.COMPLETED.value: "✔️",
    }

    lines = [f"📋 <b>Все записи ({len(bookings)}):</b>\n"]
    for b in bookings:
        emoji = status_emoji.get(b.status, "❓")
        client_name = b.client.full_name or b.client.username or "—"
        lines.append(
            f"{emoji} <b>#{b.id}</b> | {client_name}\n"
            f"   💅 {b.service} | 📅 {b.booking_date.strftime('%d.%m.%Y')} {b.booking_time.strftime('%H:%M')}\n"
            f"   📞 {b.phone} | 💰 {b.price} ₽\n"
        )

    # Telegram лимит ~4096 символов — разбиваем при необходимости
    text = "\n".join(lines)
    for i in range(0, len(text), 4000):
        await message.answer(text[i:i + 4000], reply_markup=admin_menu_kb(), parse_mode="HTML")


# ─── Записи по дате ────────────────────────────────────────────────

@router.message(F.text == "📅 Записи по дате")
async def bookings_by_date_start(message: Message, state: FSMContext) -> None:
    """Запрос даты для фильтрации."""
    if not _is_admin(message.from_user.id):
        return
    await state.set_state(AdminSG.date_pick)
    await message.answer(
        "📅 Укажите дату в формате <b>DD.MM.YYYY</b>:",
        reply_markup=back_kb(),
        parse_mode="HTML",
    )


@router.message(AdminSG.date_pick, F.text)
async def bookings_by_date(message: Message, state: FSMContext) -> None:
    """Показать записи за указанную дату."""
    if not _is_admin(message.from_user.id):
        return
    if message.text == "🏠 В главное меню":
        await state.clear()
        await message.answer("🛡 <b>Админ-панель</b>\n\nВыберите действие:", reply_markup=admin_menu_kb(), parse_mode="HTML")
        return

    target = parse_date(message.text.strip())
    if target is None:
        await message.answer("❌ Некорректный формат даты. Используйте DD.MM.YYYY:")
        return

    bookings = await svc.get_bookings_by_date(target)
    await state.clear()

    if not bookings:
        await message.answer(
            f"📭 На {target.strftime('%d.%m.%Y')} записей нет.",
            reply_markup=admin_menu_kb(),
        )
        return

    status_emoji = {
        BookingStatus.CONFIRMED.value: "✅",
        BookingStatus.PENDING.value:   "⏳",
        BookingStatus.CANCELLED.value: "❌",
        BookingStatus.COMPLETED.value: "✔️",
    }

    lines = [f"📅 <b>Записи за {target.strftime('%d.%m.%Y')} ({len(bookings)}):</b>\n"]
    for b in bookings:
        emoji = status_emoji.get(b.status, "❓")
        client_name = b.client.full_name or b.client.username or "—"
        lines.append(
            f"{emoji} <b>#{b.id}</b> | {client_name}\n"
            f"   💅 {b.service} | 🕐 {b.booking_time.strftime('%H:%M')}\n"
            f"   📞 {b.phone} | 💰 {b.price} ₽\n"
        )

    await message.answer("\n".join(lines), reply_markup=admin_menu_kb(), parse_mode="HTML")


# ─── Удаление записи ───────────────────────────────────────────────

@router.message(F.text == "🗑 Удалить запись")
async def delete_start(message: Message, state: FSMContext) -> None:
    """Запрос ID записи для удаления."""
    if not _is_admin(message.from_user.id):
        return
    await state.set_state(AdminSG.delete_id)
    await message.answer(
        "🗑 Укажите <b>номер записи</b> для удаления (например: 5):",
        reply_markup=back_kb(),
        parse_mode="HTML",
    )


@router.message(AdminSG.delete_id, F.text)
async def delete_booking(message: Message, state: FSMContext) -> None:
    """Удалить запись по ID."""
    if not _is_admin(message.from_user.id):
        return
    if message.text == "🏠 В главное меню":
        await state.clear()
        await message.answer("🛡 <b>Админ-панель</b>\n\nВыберите действие:", reply_markup=admin_menu_kb(), parse_mode="HTML")
        return

    if not message.text.strip().isdigit():
        await message.answer("❌ Введите числовой ID записи:")
        return

    booking_id = int(message.text.strip())
    deleted = await svc.delete_booking(booking_id)
    await state.clear()

    if deleted:
        await message.answer(
            f"✅ Запись <b>#{booking_id}</b> успешно удалена!",
            reply_markup=admin_menu_kb(),
            parse_mode="HTML",
        )
    else:
        await message.answer(
            f"❌ Запись <b>#{booking_id}</b> не найдена.",
            reply_markup=admin_menu_kb(),
            parse_mode="HTML",
        )


# ─── Смена статуса ─────────────────────────────────────────────────

@router.message(F.text == "🔄 Статус записи")
async def status_start(message: Message, state: FSMContext) -> None:
    """Запрос ID записи для смены статуса."""
    if not _is_admin(message.from_user.id):
        return
    await state.set_state(AdminSG.status_id)
    await message.answer(
        "🔄 Укажите <b>номер записи</b> для изменения статуса:",
        reply_markup=back_kb(),
        parse_mode="HTML",
    )


@router.message(AdminSG.status_id, F.text)
async def status_pick(message: Message, state: FSMContext) -> None:
    """Выбор нового статуса."""
    if not _is_admin(message.from_user.id):
        return
    if message.text == "🏠 В главное меню":
        await state.clear()
        await message.answer("🛡 <b>Админ-панель</b>\n\nВыберите действие:", reply_markup=admin_menu_kb(), parse_mode="HTML")
        return

    if not message.text.strip().isdigit():
        await message.answer("❌ Введите числовой ID записи:")
        return

    await state.update_data(status_booking_id=int(message.text.strip()))

    # Показываем inline-кнопки со статусами
    from keyboards.inline import booking_actions_kb
    await state.set_state(AdminSG.status_val)
    await message.answer(
        "Выберите новый статус:",
        reply_markup=booking_actions_kb(int(message.text.strip())),
    )


@router.callback_query(F.data.startswith("adm_status:"))
async def status_change(callback: CallbackQuery, state: FSMContext) -> None:
    """Обработка inline-кнопки смены статуса."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    _, booking_id_str, new_status = callback.data.split(":")
    booking_id = int(booking_id_str)

    try:
        status = BookingStatus(new_status)
    except ValueError:
        await callback.answer("❌ Неизвестный статус", show_alert=True)
        return

    updated = await svc.update_booking_status(booking_id, status)
    await state.clear()

    if updated:
        status_names = {
            BookingStatus.CONFIRMED: "✅ Подтверждена",
            BookingStatus.CANCELLED: "❌ Отменена",
            BookingStatus.COMPLETED: "✔️ Выполнена",
            BookingStatus.PENDING:   "⏳ Ожидает",
        }
        await callback.message.edit_text(
            f"✅ Статус записи <b>#{booking_id}</b> изменён на: "
            f"<b>{status_names.get(status, status.value)}</b>",
            parse_mode="HTML",
        )
        await callback.message.answer("Выберите действие:", reply_markup=admin_menu_kb())
    else:
        await callback.message.edit_text(
            f"❌ Запись <b>#{booking_id}</b> не найдена.",
            parse_mode="HTML",
        )
    await callback.answer()


# ─── Рассылка ──────────────────────────────────────────────────────

@router.message(F.text == "📢 Рассылка")
async def broadcast_start(message: Message, state: FSMContext) -> None:
    """Начало рассылки — запрос текста сообщения."""
    if not _is_admin(message.from_user.id):
        return
    await state.set_state(AdminSG.broadcast)
    await message.answer(
        "📢 Введите текст рассылки.\n"
        "Будет отправлен всем клиентам, у которых есть записи.\n\n"
        "Для отмены нажмите «🏠 В главное меню».",
        reply_markup=back_kb(),
    )


@router.message(AdminSG.broadcast, F.text)
async def broadcast_send(message: Message, state: FSMContext, bot: Bot) -> None:
    """Отправить рассылку всем клиентам."""
    if not _is_admin(message.from_user.id):
        return
    if message.text == "🏠 В главное меню":
        await state.clear()
        await message.answer("🛡 <b>Админ-панель</b>\n\nВыберите действие:", reply_markup=admin_menu_kb(), parse_mode="HTML")
        return

    text = message.text.strip()
    await state.clear()

    client_ids = await svc.get_all_client_ids()
    if not client_ids:
        await message.answer(
            "📭 Нет клиентов для рассылки.",
            reply_markup=admin_menu_kb(),
        )
        return

    sent = 0
    failed = 0
    for uid in client_ids:
        try:
            await bot.send_message(uid, f"📬 <b>Сообщение от салона:</b>\n\n{text}", parse_mode="HTML")
            sent += 1
        except Exception:
            failed += 1
            logger.debug("Не удалось отправить сообщение пользователю %s", uid)

    await message.answer(
        f"📢 Рассылка завершена!\n\n"
        f"✅ Отправлено: {sent}\n"
        f"❌ Ошибок: {failed}",
        reply_markup=admin_menu_kb(),
    )


# ─── Настройки бота ─────────────────────────────────────────────────

@router.message(F.text == "⚙️ Настройки")
async def settings_menu(message: Message, state: FSMContext) -> None:
    """Главное меню настроек."""
    if not _is_admin(message.from_user.id):
        return
    await state.clear()
    await message.answer(
        "⚙️ <b>Настройки бота</b>\n\n"
        "Выберите, что хотите изменить:",
        reply_markup=settings_categories_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "settings:back")
async def settings_back(callback: CallbackQuery, state: FSMContext) -> None:
    """Возврат к категориям настроек."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    await state.clear()
    await callback.message.edit_text(
        "⚙️ <b>Настройки бота</b>\n\nВыберите, что хотите изменить:",
        reply_markup=settings_categories_kb(),
        parse_mode="HTML",
    )
    await callback.answer()


# ─── Прайс-лист ─────────────────────────────────────────────────────

@router.callback_query(F.data == "settings:prices")
async def settings_prices(callback: CallbackQuery) -> None:
    """Показать текущий прайс для редактирования."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    prices = await ssettings.get_all_prices()
    await callback.message.edit_text(
        "💲 <b>Прайс-лист</b>\n\nНажмите на услугу, чтобы изменить цену:",
        reply_markup=settings_prices_kb(prices),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("set:price:"))
async def settings_price_pick(callback: CallbackQuery, state: FSMContext) -> None:
    """Выбрана услуга — запрос новой цены."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    service_name = callback.data.split(":", 2)[2]
    await state.update_data(settings_key=f"price:{service_name}")
    await state.set_state(AdminSG.settings_edit)
    await callback.message.edit_text(
        f"💲 Услуга: <b>{service_name}</b>\n\n"
        "Введите новую цену (число в рублях):",
        reply_markup=settings_simple_kb(""),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "set:price_add")
async def settings_price_add(callback: CallbackQuery, state: FSMContext) -> None:
    """Добавить новую услугу."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    await state.update_data(settings_key="price_add")
    await state.set_state(AdminSG.settings_edit)
    await callback.message.edit_text(
        "➕ <b>Добавление услуги</b>\n\n"
        "Введите название услуги:",
        parse_mode="HTML",
    )
    await callback.answer()


# ─── Контакты ───────────────────────────────────────────────────────

@router.callback_query(F.data == "settings:contacts")
async def settings_contacts(callback: CallbackQuery) -> None:
    """Показать контакты для редактирования."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    contacts = await ssettings.get_contacts()
    await callback.message.edit_text(
        "📞 <b>Контакты</b>\n\nНажмите, чтобы изменить:",
        reply_markup=settings_contacts_kb(contacts),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("set:contact:"))
async def settings_contact_pick(callback: CallbackQuery, state: FSMContext) -> None:
    """Выбран контакт — запрос нового значения."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    contact_key = callback.data.split(":", 2)[2]
    labels = {"phone": "Телефон", "telegram": "Telegram", "instagram": "Instagram"}
    await state.update_data(settings_key=f"contact:{contact_key}")
    await state.set_state(AdminSG.settings_edit)
    await callback.message.edit_text(
        f"📞 {labels.get(contact_key, contact_key)}\n\n"
        "Введите новое значение:",
        reply_markup=settings_simple_kb(""),
        parse_mode="HTML",
    )
    await callback.answer()


# ─── Адрес ──────────────────────────────────────────────────────────

@router.callback_query(F.data == "settings:address")
async def settings_address(callback: CallbackQuery, state: FSMContext) -> None:
    """Показать текущий адрес."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    addr = await ssettings.get_address()
    await state.update_data(settings_key="address:main")
    await state.set_state(AdminSG.settings_edit)
    await callback.message.edit_text(
        f"📍 <b>Текущий адрес:</b>\n\n{addr}\n\n"
        "Введите новый адрес (или нажмите «◀️ Назад»):",
        reply_markup=settings_simple_kb(""),
        parse_mode="HTML",
    )
    await callback.answer()


# ─── Режим работы ───────────────────────────────────────────────────

@router.callback_query(F.data == "settings:schedule")
async def settings_schedule(callback: CallbackQuery, state: FSMContext) -> None:
    """Показать текущий режим работы."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    sched = await ssettings.get_schedule()
    await state.update_data(settings_key="schedule:hours")
    await state.set_state(AdminSG.settings_edit)
    await callback.message.edit_text(
        f"🕐 <b>Режим работы:</b>\n\n{sched}\n\n"
        "Введите новый режим (или нажмите «◀️ Назад»):",
        reply_markup=settings_simple_kb(""),
        parse_mode="HTML",
    )
    await callback.answer()


# ─── Название салона ────────────────────────────────────────────────

@router.callback_query(F.data == "settings:salon")
async def settings_salon(callback: CallbackQuery, state: FSMContext) -> None:
    """Показать текущее название салона."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    salon = await ssettings.get_salon_name()
    await state.update_data(settings_key="salon:name")
    await state.set_state(AdminSG.settings_edit)
    await callback.message.edit_text(
        f"💇 <b>Название салона:</b>\n\n{salon}\n\n"
        "Введите новое название (или нажмите «◀️ Назад»):",
        reply_markup=settings_simple_kb(""),
        parse_mode="HTML",
    )
    await callback.answer()


# ─── Приветствие ────────────────────────────────────────────────────

@router.callback_query(F.data == "settings:greeting")
async def settings_greeting(callback: CallbackQuery, state: FSMContext) -> None:
    """Показать текущее приветствие."""
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔", show_alert=True)
        return
    greet = await ssettings.get_greeting()
    await state.update_data(settings_key="greeting:text")
    await state.set_state(AdminSG.settings_edit)
    await callback.message.edit_text(
        f"💬 <b>Текущее приветствие:</b>\n\n{greet}\n\n"
        "Введите новый текст (или нажмите «◀️ Назад»):",
        reply_markup=settings_simple_kb(""),
        parse_mode="HTML",
    )
    await callback.answer()


# ─── Сохранение нового значения ─────────────────────────────────────

@router.message(AdminSG.settings_edit, F.text)
async def settings_save(message: Message, state: FSMContext) -> None:
    """Сохранить новое значение настройки."""
    if not _is_admin(message.from_user.id):
        return
    if message.text == "🏠 В главное меню":
        await state.clear()
        await message.answer("🛡 <b>Админ-панель</b>\n\nВыберите действие:", reply_markup=admin_menu_kb(), parse_mode="HTML")
        return

    data = await state.get_data()
    key = data.get("settings_key", "")

    if key == "price_add":
        # Сначала сохраняем название, теперь ждём цену
        await state.update_data(settings_key=f"price:{message.text.strip()}")
        await message.answer(
            f"💲 Услуга: <b>{message.text.strip()}</b>\n\n"
            "Введите цену (число в рублях):",
            parse_mode="HTML",
        )
        return

    if not key:
        await state.clear()
        await message.answer("❌ Ошибка: не выбрана настройка.", reply_markup=admin_menu_kb())
        return

    value = message.text.strip()

    # Валидация цены
    if key.startswith("price:") and not value.isdigit():
        await message.answer("❌ Цена должна быть числом. Попробуйте ещё раз:")
        return

    await ssettings.set_setting(key, value)
    await state.clear()

    # Красивое имя настройки
    setting_names = {
        "salon:name":        "💇 Название салона",
        "address:main":      "📍 Адрес",
        "schedule:hours":    "🕐 Режим работы",
        "greeting:text":     "💬 Приветствие",
    }
    label = setting_names.get(key, key)

    await message.answer(
        f"✅ Настройка <b>{label}</b> обновлена!\n\n"
        f"Новое значение:\n<code>{value}</code>",
        reply_markup=admin_menu_kb(),
        parse_mode="HTML",
    )
