"""
Состояния FSM для записи на маникюр (aiogram 3.x).

Порядок состояний:
name → phone → service → date → time → comment → confirm
"""

from aiogram.fsm.state import State, StatesGroup


class BookingSG(StatesGroup):
    """Группа состояний процесса записи."""

    name    = State()   # ввод имени
    phone   = State()   # ввод телефона
    service = State()   # выбор услуги
    date    = State()   # выбор даты
    time    = State()   # выбор времени
    comment = State()   # комментарий (опционально)
    confirm = State()   # подтверждение


class AdminSG(StatesGroup):
    """Состояния админ-панели."""

    broadcast = State()       # ввод текста рассылки
    date_pick = State()       # выбор даты для просмотра
    delete_id = State()       # ввод ID записи для удаления
    status_id = State()       # ввод ID записи для смены статуса
    status_val = State()      # выбор нового статуса
    # Настройки
    settings_pick = State()   # выбор категории настроек
    settings_edit = State()   # ввод нового значения
