"""Обработчики для управления ключевыми словами."""
import logging
from aiogram import Router, F
from aiogram.filters import Command, StateFilter
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

logger = logging.getLogger("museum_bot.handlers.keywords")

router = Router()


class KeywordStates(StatesGroup):
    """Состояния для работы с ключевыми словами."""
    waiting_for_keyword = State()


def get_keywords_keyboard(keywords: list) -> InlineKeyboardMarkup:
    """
    Создает клавиатуру со списком ключевых слов.

    Args:
        keywords: список ключевых слов

    Returns:
        Inline клавиатура
    """
    buttons = []

    for keyword in keywords:
        buttons.append([
            InlineKeyboardButton(
                text=f"🔑 {keyword}",
                callback_data=f"keyword_info_{keyword}"
            ),
            InlineKeyboardButton(
                text="❌",
                callback_data=f"keyword_delete_{keyword}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="➕ Добавить ключевое слово",
            callback_data="keyword_add"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(Command("keywords"))
@router.message(F.text == "⚙️ Ключевые слова")
async def show_keywords(message: Message):
    """Показывает все ключевые слова."""
    from app_context import app_context

    telethon_monitor = app_context.telethon_monitor
    if not telethon_monitor:
        await message.answer("❌ Telethon монитор не инициализирован")
        return

    keywords = telethon_monitor.get_keywords()

    if not keywords:
        text = """
⚙️ <b>Ключевые слова</b>

У вас пока нет ключевых слов для мониторинга.

Нажмите на кнопку ниже, чтобы добавить первое ключевое слово.
"""
    else:
        keywords_list = "\n".join([f"• {kw}" for kw in keywords])
        text = f"""
⚙️ <b>Ключевые слова</b>

Всего ключевых слов: <b>{len(keywords)}</b>

{keywords_list}

Нажмите на ключевое слово для информации или ❌ для удаления.
"""

    await message.answer(
        text,
        reply_markup=get_keywords_keyboard(keywords),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "keyword_add")
async def callback_add_keyword(callback: CallbackQuery, state: FSMContext):
    """Начинает процесс добавления ключевого слова."""
    await callback.message.edit_text(
        "✍️ Введите новое ключевое слово для мониторинга:\n\n"
        "Например: <code>Национальный музей РТ</code>\n\n"
        "Или отправьте /cancel для отмены",
        parse_mode="HTML"
    )

    await state.set_state(KeywordStates.waiting_for_keyword)
    await callback.answer()


@router.message(KeywordStates.waiting_for_keyword)
async def process_new_keyword(message: Message, state: FSMContext):
    """Обрабатывает новое ключевое слово."""
    from app_context import app_context
    from utils.helpers import save_config

    telethon_monitor = app_context.telethon_monitor
    config = app_context.config
    keyword = message.text.strip()

    if not keyword:
        await message.answer("❌ Ключевое слово не может быть пустым")
        return

    if len(keyword) < 3:
        await message.answer("❌ Ключевое слово должно содержать минимум 3 символа")
        return

    # Добавляем в монитор
    telethon_monitor.add_keywords([keyword])

    # Обновляем конфигурацию
    if "keywords" not in config:
        config["keywords"] = []

    if keyword not in config["keywords"]:
        config["keywords"].append(keyword)
        save_config(config)

    await message.answer(
        f"✅ Ключевое слово добавлено:\n<code>{keyword}</code>",
        parse_mode="HTML"
    )

    await state.clear()

    # Показываем обновленный список
    keywords = telethon_monitor.get_keywords()
    await message.answer(
        f"⚙️ Всего ключевых слов: <b>{len(keywords)}</b>",
        reply_markup=get_keywords_keyboard(keywords),
        parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("keyword_delete_"))
async def callback_delete_keyword(callback: CallbackQuery):
    """Удаляет ключевое слово."""
    from app_context import app_context
    from utils.helpers import save_config

    telethon_monitor = app_context.telethon_monitor
    config = app_context.config
    keyword = callback.data.replace("keyword_delete_", "")

    # Удаляем из монитора
    success = telethon_monitor.remove_keyword(keyword)

    if success:
        # Обновляем конфигурацию
        if "keywords" in config and keyword in config["keywords"]:
            config["keywords"].remove(keyword)
            save_config(config)

        await callback.answer(f"✅ Удалено: {keyword}")

        # Обновляем список
        keywords = telethon_monitor.get_keywords()

        if keywords:
            text = f"⚙️ Осталось ключевых слов: <b>{len(keywords)}</b>"
        else:
            text = "⚙️ <b>Ключевые слова</b>\n\nВсе ключевые слова удалены."

        await callback.message.edit_text(
            text,
            reply_markup=get_keywords_keyboard(keywords),
            parse_mode="HTML"
        )
    else:
        await callback.answer("❌ Ошибка удаления", show_alert=True)


@router.callback_query(F.data.startswith("keyword_info_"))
async def callback_keyword_info(callback: CallbackQuery):
    """Показывает информацию о ключевом слове."""
    keyword = callback.data.replace("keyword_info_", "")

    # Получаем статистику по этому ключевому слову
    # Для упрощения просто показываем информацию
    info_text = f"""
🔑 <b>Ключевое слово:</b> {keyword}

Это ключевое слово используется для поиска упоминаний в Telegram-каналах.

Бот будет находить все сообщения, содержащие это словосочетание.
"""

    await callback.answer()
    await callback.message.answer(info_text, parse_mode="HTML")


@router.message(Command("cancel"))
@router.message(F.text.lower() == "отмена")
async def cancel_handler(message: Message, state: FSMContext):
    """Отменяет текущее действие."""
    current_state = await state.get_state()

    if current_state is None:
        await message.answer("Нечего отменять")
        return

    await state.clear()
    await message.answer("✅ Действие отменено")
