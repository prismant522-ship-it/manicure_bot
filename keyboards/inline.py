"""
Inline-клавиатуры (кнопки встроены в сообщение).

Используются для выбора услуг, дат, времени и статусов.
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def services_kb(prices: dict[str, int] | None = None) -> InlineKeyboardMarkup:
    """Кнопки для выбора услуги из прайс-листа."""
    if prices is None:
        # Fallback на дефолт (если БД ещё не заполнена)
        from config import settings
        prices = settings.services
    buttons = [
        [InlineKeyboardButton(
            text=f"{name} — {price} ₽",
            callback_data=f"service:{name}",
        )]
        for name, price in prices.items()
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def time_slots_kb(slots: list[str]) -> InlineKeyboardMarkup:
    """Кнопки свободных временных слотов (по 3 в ряд)."""
    rows: list[list[InlineKeyboardButton]] = []
    for i in range(0, len(slots), 3):
        row = [
            InlineKeyboardButton(text=slot, callback_data=f"time:{slot}")
            for slot in slots[i:i + 3]
        ]
        rows.append(row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def dates_kb(dates: list[str]) -> InlineKeyboardMarkup:
    """Кнопки с ближайшими свободными датами."""
    buttons = [
        [InlineKeyboardButton(text=d, callback_data=f"date:{d}")]
        for d in dates
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def confirm_inline_kb() -> InlineKeyboardMarkup:
    """Подтверждение / отмена записи (inline-вариант)."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Подтвердить", callback_data="booking:confirm"),
            InlineKeyboardButton(text="❌ Отменить",    callback_data="booking:cancel"),
        ],
    ])


def booking_actions_kb(booking_id: int) -> InlineKeyboardMarkup:
    """Действия над конкретной записью (в админке)."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Подтверждена", callback_data=f"adm_status:{booking_id}:confirmed"),
            InlineKeyboardButton(text="✔ Выполнена",    callback_data=f"adm_status:{booking_id}:completed"),
        ],
        [
            InlineKeyboardButton(text="❌ Отменена",     callback_data=f"adm_status:{booking_id}:cancelled"),
        ],
    ])


# ─── Настройки ──────────────────────────────────────────────────────

def settings_categories_kb() -> InlineKeyboardMarkup:
    """Категории настроек для редактирования."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💇 Название салона", callback_data="settings:salon")],
        [InlineKeyboardButton(text="💲 Прайс-лист",    callback_data="settings:prices")],
        [InlineKeyboardButton(text="📞 Контакты",      callback_data="settings:contacts")],
        [InlineKeyboardButton(text="📍 Адрес",         callback_data="settings:address")],
        [InlineKeyboardButton(text="🕐 Режим работы",  callback_data="settings:schedule")],
        [InlineKeyboardButton(text="💬 Приветствие",   callback_data="settings:greeting")],
    ])


def settings_prices_kb(prices: dict[str, int]) -> InlineKeyboardMarkup:
    """Кнопки услуг для редактирования цен."""
    buttons = [
        [InlineKeyboardButton(
            text=f"{name} — {price} ₽",
            callback_data=f"set:price:{name}",
        )]
        for name, price in prices.items()
    ]
    buttons.append([InlineKeyboardButton(text="➕ Добавить услугу", callback_data="set:price_add")])
    buttons.append([InlineKeyboardButton(text="🗑 Удалить услугу",  callback_data="set:price_del")])
    buttons.append([InlineKeyboardButton(text="◀️ Назад",           callback_data="settings:back")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def settings_contacts_kb(contacts: dict[str, str]) -> InlineKeyboardMarkup:
    """Кнопки контактов для редактирования."""
    labels = {"phone": "📞 Телефон", "telegram": "💬 Telegram", "instagram": "📷 Instagram"}
    buttons = [
        [InlineKeyboardButton(
            text=f"{labels.get(k, k)}: {v}",
            callback_data=f"set:contact:{k}",
        )]
        for k, v in contacts.items()
    ]
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="settings:back")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def settings_simple_kb(setting_key: str) -> InlineKeyboardMarkup:
    """Кнопка «Назад» для одиночных настроек (адрес, режим, приветствие)."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Назад", callback_data="settings:back")],
    ])
