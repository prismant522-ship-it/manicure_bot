"""
Reply-клавиатуры (нижняя панель кнопок в Telegram).

Используются в основном меню и during FSM.
"""

from aiogram.types import ReplyKeyboardMarkup, KeyboardButton


def main_menu_kb() -> ReplyKeyboardMarkup:
    """Главное меню бота — шесть кнопок по две в ряд."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="💅 Записаться"), KeyboardButton(text="📅 Мои записи")],
            [KeyboardButton(text="💲 Прайс"),       KeyboardButton(text="📞 Связаться")],
            [KeyboardButton(text="❓ Вопросы")],
        ],
        resize_keyboard=True,
    )


def confirm_kb() -> ReplyKeyboardMarkup:
    """Кнопки подтверждения действия."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ Да, подтверждаю"), KeyboardButton(text="❌ Отмена")],
        ],
        resize_keyboard=True,
    )


def admin_menu_kb() -> ReplyKeyboardMarkup:
    """Админ-панель."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📋 Все записи"), KeyboardButton(text="📅 Записи по дате")],
            [KeyboardButton(text="🗑 Удалить запись"), KeyboardButton(text="🔄 Статус записи")],
            [KeyboardButton(text="📢 Рассылка"), KeyboardButton(text="⚙️ Настройки")],
            [KeyboardButton(text="🏠 В главное меню")],
        ],
        resize_keyboard=True,
    )


def back_kb() -> ReplyKeyboardMarkup:
    """Кнопка «Назад» в главное меню."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="🏠 В главное меню")]],
        resize_keyboard=True,
    )


def skip_kb() -> ReplyKeyboardMarkup:
    """Кнопка «Пропустить» для необязательных шагов."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="⏭ Пропустить")],
            [KeyboardButton(text="🏠 В главное меню")],
        ],
        resize_keyboard=True,
    )
