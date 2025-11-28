"""Настройка логирования для бота."""
import logging
import os
from logging.handlers import RotatingFileHandler
from typing import Optional


def setup_logging(
    log_file: str = "logs/bot.log",
    log_level: str = "INFO",
    max_bytes: int = 10485760,  # 10MB
    backup_count: int = 5
) -> logging.Logger:
    """
    Настраивает систему логирования.

    Args:
        log_file: путь к файлу логов
        log_level: уровень логирования (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        max_bytes: максимальный размер файла логов
        backup_count: количество резервных копий логов

    Returns:
        Настроенный логгер
    """
    # Создаем директорию для логов если её нет
    os.makedirs(os.path.dirname(log_file), exist_ok=True)

    # Создаем логгер
    logger = logging.getLogger("museum_bot")
    logger.setLevel(getattr(logging, log_level.upper()))

    # Удаляем существующие обработчики
    logger.handlers.clear()

    # Формат логов
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Обработчик для файла (с ротацией)
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    file_handler.setLevel(getattr(logging, log_level.upper()))
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # Обработчик для консоли
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, log_level.upper()))
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    logger.info("=" * 80)
    logger.info("Система логирования инициализирована")
    logger.info(f"Уровень логирования: {log_level}")
    logger.info(f"Файл логов: {log_file}")
    logger.info("=" * 80)

    return logger


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    Получает логгер с указанным именем.

    Args:
        name: имя логгера (если не указано, используется "museum_bot")

    Returns:
        Логгер
    """
    if name:
        return logging.getLogger(f"museum_bot.{name}")
    return logging.getLogger("museum_bot")
