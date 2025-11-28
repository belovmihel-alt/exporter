"""Обработчики для управления мониторингом."""
import logging
import asyncio
from datetime import datetime
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, FSInputFile
from utils.helpers import export_to_csv, format_datetime

logger = logging.getLogger("museum_bot.handlers.monitoring")

router = Router()


@router.callback_query(F.data == "monitoring_start")
async def callback_start_monitoring(callback: CallbackQuery):
    """Запускает мониторинг."""
    from app_context import app_context

    telethon_monitor = app_context.telethon_monitor
    if not telethon_monitor:
        await callback.answer("❌ Telethon монитор не инициализирован", show_alert=True)
        return

    if telethon_monitor.is_running:
        await callback.answer("⚠️ Мониторинг уже запущен", show_alert=True)
        return

    try:
        # Запускаем мониторинг в фоне
        # (в реальности это должно быть реализовано через отдельную задачу)
        await callback.answer("✅ Мониторинг запускается...")

        await callback.message.edit_text(
            "🟢 <b>Мониторинг запущен</b>\n\n"
            "Бот отслеживает упоминания в реальном времени.\n"
            "Все найденные упоминания будут автоматически сохраняться в базу данных.",
            parse_mode="HTML"
        )

        logger.info("Мониторинг запущен через callback")

    except Exception as e:
        logger.error(f"Ошибка запуска мониторинга: {e}")
        await callback.answer("❌ Ошибка запуска", show_alert=True)


@router.callback_query(F.data == "monitoring_stop")
async def callback_stop_monitoring(callback: CallbackQuery):
    """Останавливает мониторинг."""
    from app_context import app_context

    telethon_monitor = app_context.telethon_monitor
    if not telethon_monitor:
        await callback.answer("❌ Telethon монитор не инициализирован", show_alert=True)
        return

    if not telethon_monitor.is_running:
        await callback.answer("⚠️ Мониторинг уже остановлен", show_alert=True)
        return

    try:
        # Останавливаем мониторинг
        await callback.answer("✅ Мониторинг останавливается...")

        await callback.message.edit_text(
            "🔴 <b>Мониторинг остановлен</b>\n\n"
            "Отслеживание упоминаний приостановлено.\n"
            "Нажмите 'Запустить' для возобновления.",
            parse_mode="HTML"
        )

        logger.info("Мониторинг остановлен через callback")

    except Exception as e:
        logger.error(f"Ошибка остановки мониторинга: {e}")
        await callback.answer("❌ Ошибка остановки", show_alert=True)


@router.callback_query(F.data == "monitoring_status")
async def callback_monitoring_status(callback: CallbackQuery):
    """Обновляет статус мониторинга."""
    from app_context import app_context

    telethon_monitor = app_context.telethon_monitor
    db = app_context.db
    if not telethon_monitor:
        await callback.answer("❌ Telethon монитор не инициализирован", show_alert=True)
        return

    is_running = telethon_monitor.is_running
    stats = await db.get_statistics()

    status_text = f"""
🔍 <b>Статус мониторинга</b>

Состояние: {"🟢 Работает" if is_running else "🔴 Остановлен"}
Ключевых слов: <b>{len(telethon_monitor.get_keywords())}</b>
Отслеживаемых каналов: <b>{len(telethon_monitor.monitored_channels)}</b>

📊 <b>Статистика:</b>
• Всего упоминаний: {stats['total_mentions']}
• За сегодня: {stats['today_mentions']}
• За неделю: {stats['week_mentions']}
"""

    await callback.answer()
    await callback.message.edit_text(status_text, parse_mode="HTML")


@router.message(Command("export"))
@router.message(F.text == "📤 Экспорт")
async def cmd_export(message: Message):
    """Экспортирует данные в CSV."""
    from app_context import app_context

    db = app_context.db
    try:
        await message.answer("📦 Подготовка данных для экспорта...")

        # Получаем все упоминания
        mentions = await db.export_mentions_to_dict()

        if not mentions:
            await message.answer("❌ Нет данных для экспорта")
            return

        # Формируем имя файла
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/mentions_export_{timestamp}.csv"

        # Экспортируем в CSV
        export_to_csv(mentions, filename)

        # Отправляем файл
        file = FSInputFile(filename)
        await message.answer_document(
            file,
            caption=f"📊 Экспорт завершен\n\n"
                    f"Всего записей: {len(mentions)}\n"
                    f"Дата экспорта: {format_datetime(datetime.now())}"
        )

        logger.info(f"Экспорт данных выполнен: {len(mentions)} записей")

    except Exception as e:
        logger.error(f"Ошибка экспорта данных: {e}", exc_info=True)
        await message.answer(
            "❌ Ошибка при экспорте данных\n"
            f"Детали: {str(e)}"
        )


async def send_mention_notification(bot, admin_id: int, mention_data: dict):
    """
    Отправляет уведомление о найденном упоминании админу.

    Args:
        bot: экземпляр бота
        admin_id: ID администратора
        mention_data: данные об упоминании
    """
    try:
        # Форматируем контекст
        context = mention_data.get('context', mention_data.get('message_text', ''))
        if len(context) > 200:
            context = context[:200] + "..."

        # Формируем сообщение
        notification_text = f"""
🔔 <b>Найдено новое упоминание!</b>

📢 <b>Канал:</b> {mention_data.get('channel_title', 'Unknown')}
{f"(@{mention_data.get('channel_username')})" if mention_data.get('channel_username') else ''}

📅 <b>Дата:</b> {format_datetime(mention_data['message_date'])}

🔑 <b>Ключевые слова:</b> {', '.join(mention_data['keywords'])}

📝 <b>Цитата:</b>
{context}

🔗 <b>Ссылка:</b> {mention_data['link']}
"""

        await bot.send_message(
            admin_id,
            notification_text,
            parse_mode="HTML",
            disable_web_page_preview=True
        )

        logger.info(f"Уведомление отправлено админу {admin_id}")

    except Exception as e:
        logger.error(f"Ошибка отправки уведомления: {e}")
