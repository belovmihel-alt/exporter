"""Обработчики для управления каналами."""
import logging
import aiosqlite
from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

logger = logging.getLogger("museum_bot.handlers.channels")

router = Router()


class ChannelStates(StatesGroup):
    """Состояния для работы с каналами."""
    waiting_for_channel = State()


def get_channels_keyboard(channels: list) -> InlineKeyboardMarkup:
    """
    Создает клавиатуру со списком каналов.

    Args:
        channels: список каналов

    Returns:
        Inline клавиатура
    """
    buttons = []

    for channel in channels:
        channel_name = channel.get('username') or channel.get('title') or str(channel.get('channel_id'))
        buttons.append([
            InlineKeyboardButton(
                text=f"📢 {channel_name}",
                callback_data=f"channel_info_{channel['channel_id']}"
            ),
            InlineKeyboardButton(
                text="❌",
                callback_data=f"channel_delete_{channel['channel_id']}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="➕ Добавить канал",
            callback_data="channel_add"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(Command("channels"))
@router.message(F.text == "📢 Каналы")
async def show_channels(message: Message):
    """Показывает все отслеживаемые каналы."""
    from app_context import app_context

    channels = await app_context.db.get_channels(active_only=True)

    if not channels:
        text = """
📢 <b>Каналы для мониторинга</b>

У вас пока нет каналов для мониторинга.

<b>Режимы работы:</b>
• <b>Автоматический</b> - поиск по всем доступным каналам
• <b>По списку</b> - только указанные каналы

Нажмите на кнопку ниже, чтобы добавить канал.
"""
    else:
        channels_list = "\n".join([
            f"• @{ch.get('username', 'N/A')} - {ch.get('title', 'N/A')}"
            for ch in channels
        ])
        text = f"""
📢 <b>Каналы для мониторинга</b>

Всего каналов: <b>{len(channels)}</b>

{channels_list}

Нажмите на канал для информации или ❌ для удаления.
"""

    await message.answer(
        text,
        reply_markup=get_channels_keyboard(channels),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "channel_add")
async def callback_add_channel(callback: CallbackQuery, state: FSMContext):
    """Начинает процесс добавления канала."""
    await callback.message.edit_text(
        "✍️ Введите username канала для добавления:\n\n"
        "Например: <code>@durov</code> или <code>durov</code>\n\n"
        "Или отправьте /cancel для отмены",
        parse_mode="HTML"
    )

    await state.set_state(ChannelStates.waiting_for_channel)
    await callback.answer()


@router.message(ChannelStates.waiting_for_channel)
async def process_new_channel(message: Message, state: FSMContext):
    """Обрабатывает новый канал."""
    from app_context import app_context

    telethon_monitor = app_context.telethon_monitor
    channel_username = message.text.strip().lstrip('@')

    if not channel_username:
        await message.answer("❌ Username канала не может быть пустым")
        return

    await message.answer(f"🔍 Проверяю канал @{channel_username}...")

    # Добавляем канал через Telethon
    success = await telethon_monitor.add_channel_to_monitoring(channel_username)

    if success:
        await message.answer(
            f"✅ Канал добавлен:\n@{channel_username}",
            parse_mode="HTML"
        )

        await state.clear()

        # Показываем обновленный список
        channels = await app_context.db.get_channels(active_only=True)
        await message.answer(
            f"📢 Всего каналов: <b>{len(channels)}</b>",
            reply_markup=get_channels_keyboard(channels),
            parse_mode="HTML"
        )
    else:
        await message.answer(
            f"❌ Не удалось добавить канал @{channel_username}\n"
            "Проверьте, что:\n"
            "• Канал существует\n"
            "• Канал публичный или вы являетесь участником\n"
            "• Username указан правильно"
        )


@router.callback_query(F.data.startswith("channel_delete_"))
async def callback_delete_channel(callback: CallbackQuery):
    """Удаляет канал из мониторинга."""
    from app_context import app_context

    db = app_context.db
    channel_id = int(callback.data.replace("channel_delete_", ""))

    try:
        # Обновляем статус канала
        async with aiosqlite.connect(db.db_path) as conn:
            await conn.execute(
                "UPDATE channels SET is_active = 0 WHERE channel_id = ?",
                (channel_id,)
            )
            await conn.commit()

        await callback.answer("✅ Канал удален из мониторинга")

        # Обновляем список
        channels = await db.get_channels(active_only=True)

        if channels:
            text = f"📢 Осталось каналов: <b>{len(channels)}</b>"
        else:
            text = "📢 <b>Каналы для мониторинга</b>\n\nВсе каналы удалены."

        await callback.message.edit_text(
            text,
            reply_markup=get_channels_keyboard(channels),
            parse_mode="HTML"
        )

    except Exception as e:
        logger.error(f"Ошибка удаления канала: {e}")
        await callback.answer("❌ Ошибка удаления", show_alert=True)


@router.callback_query(F.data.startswith("channel_info_"))
async def callback_channel_info(callback: CallbackQuery):
    """Показывает информацию о канале."""
    from app_context import app_context

    db = app_context.db
    channel_id = int(callback.data.replace("channel_info_", ""))

    # Получаем информацию о канале
    channels = await db.get_channels(active_only=False)
    channel = next((ch for ch in channels if ch['channel_id'] == channel_id), None)

    if not channel:
        await callback.answer("❌ Канал не найден", show_alert=True)
        return

    # Получаем количество упоминаний из этого канала
    mentions_count = await db.get_mentions_count(channel_id=channel_id)

    info_text = f"""
📢 <b>Информация о канале</b>

<b>ID:</b> {channel['channel_id']}
<b>Username:</b> @{channel.get('username', 'N/A')}
<b>Название:</b> {channel.get('title', 'N/A')}
<b>Добавлен:</b> {channel.get('added_at', 'N/A')}
<b>Последняя проверка:</b> {channel.get('last_checked', 'Еще не проверялся')}

<b>Найдено упоминаний:</b> {mentions_count}
"""

    await callback.answer()
    await callback.message.answer(info_text, parse_mode="HTML")
