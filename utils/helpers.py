"""Вспомогательные функции."""
import json
import csv
import os
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger("museum_bot.helpers")


def load_config(config_path: str = "config.json") -> Dict[str, Any]:
    """
    Загружает конфигурацию из JSON файла.

    Args:
        config_path: путь к файлу конфигурации

    Returns:
        Словарь с конфигурацией

    Raises:
        FileNotFoundError: если файл не найден
        json.JSONDecodeError: если JSON невалиден
    """
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
            logger.info(f"Конфигурация загружена из {config_path}")
            return config
    except FileNotFoundError:
        logger.error(f"Файл конфигурации не найден: {config_path}")
        logger.error("Создайте config.json на основе config.example.json")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"Ошибка парсинга JSON в {config_path}: {e}")
        raise


def save_config(config: Dict[str, Any], config_path: str = "config.json") -> None:
    """
    Сохраняет конфигурацию в JSON файл.

    Args:
        config: словарь с конфигурацией
        config_path: путь к файлу конфигурации
    """
    try:
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
            logger.info(f"Конфигурация сохранена в {config_path}")
    except Exception as e:
        logger.error(f"Ошибка сохранения конфигурации: {e}")
        raise


def format_datetime(dt: datetime, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """
    Форматирует datetime объект в строку.

    Args:
        dt: datetime объект
        format_str: формат вывода

    Returns:
        Отформатированная строка
    """
    return dt.strftime(format_str)


def truncate_text(text: str, max_length: int = 200, suffix: str = "...") -> str:
    """
    Обрезает текст до указанной длины.

    Args:
        text: исходный текст
        max_length: максимальная длина
        suffix: суффикс для обрезанного текста

    Returns:
        Обрезанный текст
    """
    if not text:
        return ""

    if len(text) <= max_length:
        return text

    return text[:max_length - len(suffix)].rstrip() + suffix


def escape_markdown(text: str) -> str:
    """
    Экранирует специальные символы Markdown.

    Args:
        text: исходный текст

    Returns:
        Экранированный текст
    """
    if not text:
        return ""

    escape_chars = r'_*[]()~`>#+-=|{}.!'
    return ''.join(f'\\{char}' if char in escape_chars else char for char in text)


def format_channel_link(channel_username: str, message_id: Optional[int] = None) -> str:
    """
    Форматирует ссылку на канал или сообщение.

    Args:
        channel_username: username канала (с @ или без)
        message_id: ID сообщения (опционально)

    Returns:
        Отформатированная ссылка
    """
    # Убираем @ если есть
    username = channel_username.lstrip('@')

    if message_id:
        return f"https://t.me/{username}/{message_id}"
    else:
        return f"https://t.me/{username}"


def export_to_csv(data: List[Dict[str, Any]], output_path: str) -> None:
    """
    Экспортирует данные в CSV файл.

    Args:
        data: список словарей с данными
        output_path: путь к выходному файлу

    Raises:
        ValueError: если data пустой
    """
    if not data:
        raise ValueError("Нет данных для экспорта")

    try:
        # Создаем директорию если её нет
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # Получаем заголовки из первого элемента
        headers = list(data[0].keys())

        with open(output_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            writer.writerows(data)

        logger.info(f"Данные экспортированы в {output_path} ({len(data)} записей)")

    except Exception as e:
        logger.error(f"Ошибка экспорта в CSV: {e}")
        raise


def chunk_list(lst: List[Any], chunk_size: int) -> List[List[Any]]:
    """
    Разбивает список на части указанного размера.

    Args:
        lst: исходный список
        chunk_size: размер каждой части

    Returns:
        Список частей
    """
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def sanitize_filename(filename: str) -> str:
    """
    Очищает имя файла от недопустимых символов.

    Args:
        filename: исходное имя файла

    Returns:
        Очищенное имя файла
    """
    # Заменяем недопустимые символы
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')

    return filename


def get_timestamp() -> str:
    """
    Возвращает текущую метку времени в формате ISO.

    Returns:
        Строка с меткой времени
    """
    return datetime.now().isoformat()


def ensure_directory(directory: str) -> None:
    """
    Создает директорию если её не существует.

    Args:
        directory: путь к директории
    """
    os.makedirs(directory, exist_ok=True)
    logger.debug(f"Директория подготовлена: {directory}")
