"""Обработчики основных команд меню."""
import logging
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

logger = logging.getLogger("museum_bot.handlers.menu")

router = Router()


def get_main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Возвращает клавиатуру главного меню."""
    keyboard = [
        [
            KeyboardButton(text="⚙️ Ключевые слова"),
            KeyboardButton(text="📢 Каналы")
        ],
        [
            KeyboardButton(text="📊 Статистика"),
            KeyboardButton(text="▶️ Старт/Стоп")
        ],
        [
            KeyboardButton(text="📤 Экспорт"),
            KeyboardButton(text="ℹ️ Помощь")
        ]
    ]
    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        input_field_placeholder="Выберите действие..."
    )


def get_monitoring_keyboard(is_running: bool) -> InlineKeyboardMarkup:
    """
    Возвращает клавиатуру управления мониторингом.

    Args:
        is_running: статус работы мониторинга

    Returns:
        Inline клавиатура
    """
    buttons = []

    if is_running:
        buttons.append([
            InlineKeyboardButton(text="⏸ Остановить мониторинг", callback_data="monitoring_stop")
        ])
    else:
        buttons.append([
            InlineKeyboardButton(text="▶️ Запустить мониторинг", callback_data="monitoring_start")
        ])

    buttons.append([
        InlineKeyboardButton(text="🔄 Обновить статус", callback_data="monitoring_status")
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start."""
    user_id = message.from_user.id
    username = message.from_user.username or "Unknown"

    logger.info(f"Команда /start от пользователя {user_id} (@{username})")

    welcome_text = """
🏛 <b>Бот мониторинга упоминаний музея</b>

Добро пожаловать! Этот бот отслеживает упоминания музея во всех доступных Telegram-каналах.

<b>Возможности:</b>
⚙️ Управление ключевыми словами
📢 Управление каналами для мониторинга
📊 Просмотр статистики
📤 Экспорт данных в CSV
▶️ Запуск/остановка мониторинга

Используйте меню ниже для навигации или команды:
/keywords - управление ключевыми словами
/channels - управление каналами
/status - статус мониторинга
/export - экспорт данных
/help - справка
"""

    await message.answer(
        welcome_text,
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML"
    )


@router.message(Command("help"))
@router.message(F.text == "ℹ️ Помощь")
async def cmd_help(message: Message):
    """Обработчик команды /help."""
    help_text = """
📖 <b>Справка по командам</b>

<b>Основные команды:</b>
/start - запуск бота и показ главного меню
/help - эта справка

<b>Управление ключевыми словами:</b>
/keywords - показать все ключевые слова
• Добавить новое ключевое слово
• Удалить существующее

<b>Управление каналами:</b>
/channels - показать все каналы
• Добавить канал для мониторинга
• Удалить канал

<b>Мониторинг:</b>
/status - текущий статус мониторинга
• Запустить/остановить мониторинг
• Режим работы (авто/по списку)

<b>Статистика и экспорт:</b>
/export - экспортировать данные в CSV
• Все упоминания за период
• По конкретному каналу

<b>Режимы работы:</b>
1. <b>Автоматический</b> - поиск по всем доступным каналам
2. <b>По списку</b> - только указанные каналы

<b>Как это работает?</b>
Бот использует Telegram Client API для мониторинга каналов в реальном времени и поиска упоминаний по вашим ключевым словам.
"""

    await message.answer(help_text, parse_mode="HTML")


@router.message(F.text == "📊 Статистика")
async def show_statistics(message: Message):
    """Показывает статистику."""
    from app_context import app_context

    try:
        stats = await app_context.db.get_statistics()

        stats_text = f"""
📊 <b>Статистика</b>

📝 Всего упоминаний: <b>{stats['total_mentions']}</b>
📢 Отслеживаемых каналов: <b>{stats['total_channels']}</b>

📅 За сегодня: <b>{stats['today_mentions']}</b>
📆 За последние 7 дней: <b>{stats['week_mentions']}</b>
"""

        await message.answer(stats_text, parse_mode="HTML")

    except Exception as e:
        logger.error(f"Ошибка получения статистики: {e}")
        await message.answer("❌ Ошибка получения статистики")


@router.message(Command("status"))
@router.message(F.text == "▶️ Старт/Стоп")
async def show_status(message: Message):
    """Показывает статус мониторинга."""
    from app_context import app_context

    telethon_monitor = app_context.telethon_monitor
    is_running = telethon_monitor.is_running if telethon_monitor else False

    status_text = f"""
🔍 <b>Статус мониторинга</b>

Состояние: {"🟢 Работает" if is_running else "🔴 Остановлен"}
Ключевых слов: <b>{len(telethon_monitor.get_keywords()) if telethon_monitor else 0}</b>
Отслеживаемых каналов: <b>{len(telethon_monitor.monitored_channels) if telethon_monitor else 0}</b>
"""

    await message.answer(
        status_text,
        reply_markup=get_monitoring_keyboard(is_running),
        parse_mode="HTML"
    )
