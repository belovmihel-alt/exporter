"""Работа с базой данных SQLite."""
import aiosqlite
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
import os

logger = logging.getLogger("museum_bot.database")


class Database:
    """Класс для работы с базой данных упоминаний."""

    def __init__(self, db_path: str = "data/mentions.db"):
        """
        Инициализация базы данных.

        Args:
            db_path: путь к файлу базы данных
        """
        self.db_path = db_path
        self._ensure_directory()

    def _ensure_directory(self) -> None:
        """Создает директорию для базы данных если её нет."""
        db_dir = os.path.dirname(self.db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)

    async def init_db(self) -> None:
        """Инициализирует структуру базы данных."""
        async with aiosqlite.connect(self.db_path) as db:
            # Таблица упоминаний
            await db.execute("""
                CREATE TABLE IF NOT EXISTS mentions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    channel_id INTEGER NOT NULL,
                    channel_username TEXT,
                    channel_title TEXT,
                    message_id INTEGER NOT NULL,
                    message_text TEXT NOT NULL,
                    message_date TIMESTAMP NOT NULL,
                    keywords TEXT NOT NULL,
                    context TEXT,
                    link TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(channel_id, message_id)
                )
            """)

            # Таблица каналов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS channels (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    channel_id INTEGER UNIQUE NOT NULL,
                    username TEXT,
                    title TEXT,
                    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_checked TIMESTAMP,
                    is_active BOOLEAN DEFAULT 1
                )
            """)

            # Таблица ключевых слов
            await db.execute("""
                CREATE TABLE IF NOT EXISTS keywords (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    keyword TEXT UNIQUE NOT NULL,
                    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT 1
                )
            """)

            # Таблица статистики
            await db.execute("""
                CREATE TABLE IF NOT EXISTS statistics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date DATE NOT NULL,
                    mentions_found INTEGER DEFAULT 0,
                    channels_checked INTEGER DEFAULT 0,
                    errors_count INTEGER DEFAULT 0,
                    UNIQUE(date)
                )
            """)

            # Индексы для быстрого поиска
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_mentions_date
                ON mentions(message_date)
            """)

            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_mentions_channel
                ON mentions(channel_id)
            """)

            await db.commit()
            logger.info("База данных инициализирована")

    async def add_mention(
        self,
        channel_id: int,
        channel_username: Optional[str],
        channel_title: Optional[str],
        message_id: int,
        message_text: str,
        message_date: datetime,
        keywords: List[str],
        context: Optional[str],
        link: str
    ) -> bool:
        """
        Добавляет новое упоминание в базу данных.

        Args:
            channel_id: ID канала
            channel_username: username канала
            channel_title: название канала
            message_id: ID сообщения
            message_text: текст сообщения
            message_date: дата сообщения
            keywords: список найденных ключевых слов
            context: контекст упоминания
            link: ссылка на сообщение

        Returns:
            True если упоминание добавлено, False если уже существует
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Преобразуем список ключевых слов в строку
                keywords_str = ", ".join(keywords)

                await db.execute("""
                    INSERT OR IGNORE INTO mentions
                    (channel_id, channel_username, channel_title, message_id,
                     message_text, message_date, keywords, context, link)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    channel_id, channel_username, channel_title, message_id,
                    message_text, message_date, keywords_str, context, link
                ))

                await db.commit()

                if db.total_changes > 0:
                    logger.info(f"Добавлено упоминание: {link}")
                    return True
                else:
                    logger.debug(f"Упоминание уже существует: {link}")
                    return False

        except Exception as e:
            logger.error(f"Ошибка добавления упоминания: {e}")
            return False

    async def get_mentions(
        self,
        limit: int = 100,
        offset: int = 0,
        channel_id: Optional[int] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Получает список упоминаний с фильтрацией.

        Args:
            limit: максимальное количество записей
            offset: смещение
            channel_id: фильтр по ID канала
            date_from: фильтр по дате (от)
            date_to: фильтр по дате (до)

        Returns:
            Список упоминаний
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row

                query = "SELECT * FROM mentions WHERE 1=1"
                params = []

                if channel_id:
                    query += " AND channel_id = ?"
                    params.append(channel_id)

                if date_from:
                    query += " AND message_date >= ?"
                    params.append(date_from)

                if date_to:
                    query += " AND message_date <= ?"
                    params.append(date_to)

                query += " ORDER BY message_date DESC LIMIT ? OFFSET ?"
                params.extend([limit, offset])

                async with db.execute(query, params) as cursor:
                    rows = await cursor.fetchall()
                    return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"Ошибка получения упоминаний: {e}")
            return []

    async def get_mentions_count(
        self,
        channel_id: Optional[int] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None
    ) -> int:
        """
        Получает количество упоминаний с фильтрацией.

        Args:
            channel_id: фильтр по ID канала
            date_from: фильтр по дате (от)
            date_to: фильтр по дате (до)

        Returns:
            Количество упоминаний
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                query = "SELECT COUNT(*) FROM mentions WHERE 1=1"
                params = []

                if channel_id:
                    query += " AND channel_id = ?"
                    params.append(channel_id)

                if date_from:
                    query += " AND message_date >= ?"
                    params.append(date_from)

                if date_to:
                    query += " AND message_date <= ?"
                    params.append(date_to)

                async with db.execute(query, params) as cursor:
                    result = await cursor.fetchone()
                    return result[0] if result else 0

        except Exception as e:
            logger.error(f"Ошибка подсчета упоминаний: {e}")
            return 0

    async def add_channel(
        self,
        channel_id: int,
        username: Optional[str] = None,
        title: Optional[str] = None
    ) -> bool:
        """
        Добавляет канал в базу данных.

        Args:
            channel_id: ID канала
            username: username канала
            title: название канала

        Returns:
            True если канал добавлен
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("""
                    INSERT OR REPLACE INTO channels
                    (channel_id, username, title, added_at)
                    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                """, (channel_id, username, title))

                await db.commit()
                logger.info(f"Добавлен канал: {username or channel_id}")
                return True

        except Exception as e:
            logger.error(f"Ошибка добавления канала: {e}")
            return False

    async def get_channels(self, active_only: bool = True) -> List[Dict[str, Any]]:
        """
        Получает список каналов.

        Args:
            active_only: только активные каналы

        Returns:
            Список каналов
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row

                query = "SELECT * FROM channels"
                if active_only:
                    query += " WHERE is_active = 1"

                async with db.execute(query) as cursor:
                    rows = await cursor.fetchall()
                    return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"Ошибка получения каналов: {e}")
            return []

    async def update_channel_check(self, channel_id: int) -> None:
        """
        Обновляет время последней проверки канала.

        Args:
            channel_id: ID канала
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("""
                    UPDATE channels
                    SET last_checked = CURRENT_TIMESTAMP
                    WHERE channel_id = ?
                """, (channel_id,))
                await db.commit()

        except Exception as e:
            logger.error(f"Ошибка обновления времени проверки канала: {e}")

    async def export_mentions_to_dict(self) -> List[Dict[str, Any]]:
        """
        Экспортирует все упоминания в список словарей (для CSV).

        Returns:
            Список упоминаний
        """
        return await self.get_mentions(limit=10000)

    async def get_statistics(self) -> Dict[str, Any]:
        """
        Получает статистику по упоминаниям.

        Returns:
            Словарь со статистикой
        """
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Общее количество упоминаний
                async with db.execute("SELECT COUNT(*) FROM mentions") as cursor:
                    total_mentions = (await cursor.fetchone())[0]

                # Количество каналов
                async with db.execute("SELECT COUNT(*) FROM channels WHERE is_active = 1") as cursor:
                    total_channels = (await cursor.fetchone())[0]

                # Упоминания за сегодня
                async with db.execute("""
                    SELECT COUNT(*) FROM mentions
                    WHERE DATE(message_date) = DATE('now')
                """) as cursor:
                    today_mentions = (await cursor.fetchone())[0]

                # Упоминания за последние 7 дней
                async with db.execute("""
                    SELECT COUNT(*) FROM mentions
                    WHERE message_date >= DATE('now', '-7 days')
                """) as cursor:
                    week_mentions = (await cursor.fetchone())[0]

                return {
                    "total_mentions": total_mentions,
                    "total_channels": total_channels,
                    "today_mentions": today_mentions,
                    "week_mentions": week_mentions
                }

        except Exception as e:
            logger.error(f"Ошибка получения статистики: {e}")
            return {
                "total_mentions": 0,
                "total_channels": 0,
                "today_mentions": 0,
                "week_mentions": 0
            }
