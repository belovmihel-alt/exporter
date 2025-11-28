"""Главный модуль Telegram-бота для мониторинга упоминаний музея."""
import asyncio
import sys
import signal
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

# Импорты модулей проекта
from database import Database
from telethon_client import TelethonMonitor
from utils.logging import setup_logging
from utils.helpers import load_config
from handlers import menu, keywords, channels, monitoring
from app_context import app_context

# Глобальные переменные
logger = None
monitoring_task = None


async def on_mention_found(mention_data: dict):
    """
    Callback функция, вызываемая при обнаружении нового упоминания.

    Args:
        mention_data: данные об упоминании
    """
    try:
        admin_id = app_context.config['telegram']['admin_id']
        await monitoring.send_mention_notification(app_context.bot, admin_id, mention_data)
    except Exception as e:
        logger.error(f"Ошибка отправки уведомления о упоминании: {e}")


async def init_app():
    """Инициализация приложения."""
    global logger

    # Загружаем конфигурацию
    try:
        config = load_config("config.json")
        app_context.set_config(config)
    except FileNotFoundError:
        print("❌ Файл config.json не найден!")
        print("Создайте config.json на основе config.example.json")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Ошибка загрузки конфигурации: {e}")
        sys.exit(1)

    # Настраиваем логирование
    log_config = config.get('logging', {})
    logger = setup_logging(
        log_file=log_config.get('file', 'logs/bot.log'),
        log_level=log_config.get('level', 'INFO'),
        max_bytes=log_config.get('max_file_size', 10485760),
        backup_count=log_config.get('backup_count', 5)
    )

    logger.info("=" * 80)
    logger.info("Запуск бота мониторинга упоминаний музея")
    logger.info("=" * 80)

    # Инициализируем базу данных
    db_config = config.get('database', {})
    db = Database(db_config.get('path', 'data/mentions.db'))
    await db.init_db()
    app_context.set_db(db)
    logger.info("База данных инициализирована")

    # Инициализируем aiogram бота
    bot_token = config['telegram']['bot_token']
    bot = Bot(
        token=bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    app_context.set_bot(bot)
    logger.info("Aiogram бот инициализирован")

    # Создаем диспетчер
    dp = Dispatcher(storage=MemoryStorage())

    # Регистрируем обработчики
    dp.include_router(menu.router)
    dp.include_router(keywords.router)
    dp.include_router(channels.router)
    dp.include_router(monitoring.router)
    logger.info("Обработчики зарегистрированы")

    # Инициализируем Telethon монитор
    try:
        telethon_config = config['telegram']
        monitoring_config = config.get('monitoring', {})

        telethon_monitor = TelethonMonitor(
            api_id=telethon_config['api_id'],
            api_hash=telethon_config['api_hash'],
            phone=telethon_config['phone'],
            keywords=config.get('keywords', []),
            database=db,
            session_name="museum_bot"
        )

        # Устанавливаем callback для уведомлений
        telethon_monitor.on_mention_found = on_mention_found
        app_context.set_telethon_monitor(telethon_monitor)

        await telethon_monitor.start()
        logger.info("Telethon монитор инициализирован")

    except KeyError as e:
        logger.error(f"Отсутствует обязательный параметр в конфигурации: {e}")
        logger.error("Проверьте config.json")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Ошибка инициализации Telethon: {e}", exc_info=True)
        sys.exit(1)

    return bot, dp, db, telethon_monitor


async def start_monitoring_task():
    """Запускает задачу мониторинга."""
    global monitoring_task

    telethon_monitor = app_context.telethon_monitor
    config = app_context.config

    if not telethon_monitor:
        logger.error("Telethon монитор не инициализирован")
        return

    logger.info("Запуск задачи мониторинга...")

    try:
        # Получаем режим работы из конфигурации
        monitoring_config = config.get('monitoring', {})
        search_mode = monitoring_config.get('search_mode', 'auto')

        if search_mode == 'auto':
            # Автоматический режим - мониторим все доступные каналы
            logger.info("Режим: автоматический мониторинг")
            await telethon_monitor.start_monitoring()
        else:
            # Режим по списку - только указанные каналы
            channels = config.get('channels', [])
            logger.info(f"Режим: мониторинг по списку ({len(channels)} каналов)")
            await telethon_monitor.start_monitoring(channels=channels)

    except Exception as e:
        logger.error(f"Ошибка в задаче мониторинга: {e}", exc_info=True)


async def shutdown(signal_type=None):
    """Корректное завершение работы бота."""
    if signal_type:
        logger.info(f"Получен сигнал {signal_type.name}, завершение работы...")
    else:
        logger.info("Завершение работы бота...")

    # Останавливаем Telethon монитор
    if app_context.telethon_monitor:
        await app_context.telethon_monitor.stop()

    # Закрываем бота
    if app_context.bot:
        await app_context.bot.session.close()

    logger.info("Бот остановлен")
    logger.info("=" * 80)


def handle_signal(sig):
    """Обработчик системных сигналов."""
    asyncio.create_task(shutdown(sig))


async def main():
    """Главная функция."""
    try:
        # Инициализация
        bot, dp, db, telethon_monitor = await init_app()

        # Уведомляем админа о запуске
        admin_id = app_context.config['telegram']['admin_id']
        try:
            await bot.send_message(
                admin_id,
                "🟢 <b>Бот запущен</b>\n\n"
                "Мониторинг упоминаний музея активен.\n"
                "Используйте /help для справки.",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"Не удалось отправить уведомление админу: {e}")

        # Настраиваем обработчики сигналов для корректного завершения
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(sig, lambda s=sig: handle_signal(s))

        logger.info("Бот запущен и готов к работе")

        # Запускаем polling
        await dp.start_polling(bot)

    except KeyboardInterrupt:
        logger.info("Получено прерывание с клавиатуры")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
    finally:
        await shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен пользователем")
    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        sys.exit(1)
