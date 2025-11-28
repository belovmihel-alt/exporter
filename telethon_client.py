"""Telethon клиент для мониторинга каналов."""
import asyncio
import logging
from typing import List, Optional, Callable
from telethon import TelegramClient, events
from telethon.tl.types import Message
from telethon.errors import FloodWaitError, ChannelPrivateError, UsernameInvalidError
from utils.filters import KeywordFilter
from utils.error_handler import ErrorHandler, handle_telethon_errors
from database import Database

logger = logging.getLogger("museum_bot.telethon_client")


class TelethonMonitor:
    """Класс для мониторинга каналов через Telethon."""

    def __init__(
        self,
        api_id: int,
        api_hash: str,
        phone: str,
        keywords: List[str],
        database: Database,
        session_name: str = "museum_bot"
    ):
        """
        Инициализация Telethon монитора.

        Args:
            api_id: Telegram API ID
            api_hash: Telegram API Hash
            phone: номер телефона
            keywords: список ключевых слов
            database: экземпляр базы данных
            session_name: имя сессии Telethon
        """
        self.api_id = api_id
        self.api_hash = api_hash
        self.phone = phone
        self.database = database
        self.session_name = session_name

        # Создаем клиент
        self.client = TelegramClient(session_name, api_id, api_hash)

        # Создаем фильтр ключевых слов
        self.keyword_filter = KeywordFilter(keywords, case_sensitive=False)

        # Обработчик ошибок
        self.error_handler = ErrorHandler(max_retries=4, base_delay=2.0)

        # Callback для уведомлений
        self.on_mention_found: Optional[Callable] = None

        # Список отслеживаемых каналов
        self.monitored_channels: List[str] = []

        # Флаг работы
        self.is_running = False

    async def start(self) -> None:
        """Запускает Telethon клиент."""
        try:
            logger.info("Запуск Telethon клиента...")
            await self.client.start(phone=self.phone)

            if await self.client.is_user_authorized():
                me = await self.client.get_me()
                logger.info(f"Telethon клиент запущен: {me.first_name} (@{me.username})")
                self.is_running = True
            else:
                logger.error("Не удалось авторизоваться в Telethon")

        except Exception as e:
            logger.error(f"Ошибка запуска Telethon клиента: {e}", exc_info=True)
            raise

    async def stop(self) -> None:
        """Останавливает Telethon клиент."""
        try:
            logger.info("Остановка Telethon клиента...")
            self.is_running = False
            await self.client.disconnect()
            logger.info("Telethon клиент остановлен")

        except Exception as e:
            logger.error(f"Ошибка остановки Telethon клиента: {e}")

    def add_keywords(self, keywords: List[str]) -> None:
        """
        Добавляет ключевые слова для поиска.

        Args:
            keywords: список ключевых слов
        """
        for keyword in keywords:
            self.keyword_filter.add_keyword(keyword)
        logger.info(f"Добавлены ключевые слова: {', '.join(keywords)}")

    def remove_keyword(self, keyword: str) -> bool:
        """
        Удаляет ключевое слово.

        Args:
            keyword: ключевое слово для удаления

        Returns:
            True если удалено успешно
        """
        result = self.keyword_filter.remove_keyword(keyword)
        if result:
            logger.info(f"Удалено ключевое слово: {keyword}")
        return result

    def get_keywords(self) -> List[str]:
        """Возвращает список всех ключевых слов."""
        return self.keyword_filter.get_keywords()

    @handle_telethon_errors
    async def search_global(self, limit: int = 100) -> List[Message]:
        """
        Ищет упоминания по всем публичным каналам (глобальный поиск).

        Args:
            limit: максимальное количество результатов

        Returns:
            Список найденных сообщений
        """
        found_messages = []

        try:
            # Поиск по каждому ключевому слову
            for keyword in self.keyword_filter.get_keywords():
                logger.info(f"Глобальный поиск по ключевому слову: {keyword}")

                try:
                    # Используем встроенный поиск Telegram
                    async for message in self.client.iter_messages(
                        None,
                        search=keyword,
                        limit=limit
                    ):
                        if message and message.text:
                            # Проверяем, что это действительно наше ключевое слово
                            if self.keyword_filter.matches(message.text):
                                found_messages.append(message)
                                await self._process_message(message)

                except FloodWaitError as e:
                    await self.error_handler.handle_flood_wait(e)

                except Exception as e:
                    logger.error(f"Ошибка поиска по '{keyword}': {e}")

                # Небольшая задержка между запросами
                await asyncio.sleep(2)

            logger.info(f"Глобальный поиск завершен. Найдено: {len(found_messages)}")

        except Exception as e:
            logger.error(f"Ошибка глобального поиска: {e}")

        return found_messages

    @handle_telethon_errors
    async def search_in_channel(
        self,
        channel_username: str,
        limit: int = 100
    ) -> List[Message]:
        """
        Ищет упоминания в конкретном канале.

        Args:
            channel_username: username канала
            limit: максимальное количество сообщений для проверки

        Returns:
            Список найденных сообщений
        """
        found_messages = []

        try:
            logger.info(f"Поиск в канале: {channel_username}")

            # Получаем канал
            channel = await self.client.get_entity(channel_username)

            # Проходим по последним сообщениям
            async for message in self.client.iter_messages(channel, limit=limit):
                if message and message.text:
                    if self.keyword_filter.matches(message.text):
                        found_messages.append(message)
                        await self._process_message(message)

            logger.info(f"Поиск в {channel_username} завершен. Найдено: {len(found_messages)}")

        except ChannelPrivateError:
            logger.warning(f"Канал {channel_username} приватный или недоступен")

        except UsernameInvalidError:
            logger.error(f"Неверный username канала: {channel_username}")

        except Exception as e:
            logger.error(f"Ошибка поиска в канале {channel_username}: {e}")

        return found_messages

    async def start_monitoring(self, channels: Optional[List[str]] = None) -> None:
        """
        Запускает мониторинг новых сообщений в режиме реального времени.

        Args:
            channels: список каналов для мониторинга (None = все доступные)
        """
        logger.info("Запуск мониторинга новых сообщений...")

        # Определяем каналы для мониторинга
        if channels:
            self.monitored_channels = channels
        else:
            # Мониторим все доступные диалоги
            logger.info("Мониторинг всех доступных каналов")

        # Регистрируем обработчик новых сообщений
        @self.client.on(events.NewMessage(chats=channels if channels else None))
        async def handler(event):
            await self._handle_new_message(event)

        logger.info(f"Мониторинг активен для {len(self.monitored_channels) if channels else 'всех'} каналов")

        # Запускаем клиент в режиме прослушивания
        try:
            await self.client.run_until_disconnected()
        except Exception as e:
            logger.error(f"Ошибка во время мониторинга: {e}")
            raise

    async def _handle_new_message(self, event) -> None:
        """
        Обрабатывает новое сообщение.

        Args:
            event: событие нового сообщения
        """
        try:
            message = event.message

            if message and message.text:
                # Проверяем на наличие ключевых слов
                if self.keyword_filter.matches(message.text):
                    logger.info(f"Найдено новое упоминание в реальном времени!")
                    await self._process_message(message)

        except Exception as e:
            logger.error(f"Ошибка обработки нового сообщения: {e}")

    async def _process_message(self, message: Message) -> None:
        """
        Обрабатывает найденное упоминание.

        Args:
            message: сообщение Telegram
        """
        try:
            # Получаем информацию о канале
            chat = await message.get_chat()
            channel_id = chat.id
            channel_username = getattr(chat, 'username', None)
            channel_title = getattr(chat, 'title', None)

            # Находим ключевые слова
            found_keywords = self.keyword_filter.search(message.text)

            if not found_keywords:
                return

            # Извлекаем контекст
            context = self.keyword_filter.extract_context(message.text, max_length=200)

            # Формируем ссылку
            if channel_username:
                link = f"https://t.me/{channel_username}/{message.id}"
            else:
                link = f"https://t.me/c/{str(channel_id)[4:]}/{message.id}"

            # Сохраняем в базу данных
            is_new = await self.database.add_mention(
                channel_id=channel_id,
                channel_username=channel_username,
                channel_title=channel_title,
                message_id=message.id,
                message_text=message.text,
                message_date=message.date,
                keywords=found_keywords,
                context=context,
                link=link
            )

            # Если это новое упоминание и установлен callback
            if is_new and self.on_mention_found:
                await self.on_mention_found({
                    "channel_id": channel_id,
                    "channel_username": channel_username,
                    "channel_title": channel_title,
                    "message_id": message.id,
                    "message_text": message.text,
                    "message_date": message.date,
                    "keywords": found_keywords,
                    "context": context,
                    "link": link
                })

        except Exception as e:
            logger.error(f"Ошибка обработки сообщения: {e}")

    async def add_channel_to_monitoring(self, channel_username: str) -> bool:
        """
        Добавляет канал в список мониторинга.

        Args:
            channel_username: username канала

        Returns:
            True если успешно добавлен
        """
        try:
            # Проверяем, что канал существует
            channel = await self.client.get_entity(channel_username)

            # Добавляем в базу данных
            await self.database.add_channel(
                channel_id=channel.id,
                username=getattr(channel, 'username', None),
                title=getattr(channel, 'title', None)
            )

            # Добавляем в список мониторинга
            if channel_username not in self.monitored_channels:
                self.monitored_channels.append(channel_username)

            logger.info(f"Канал {channel_username} добавлен в мониторинг")
            return True

        except Exception as e:
            logger.error(f"Ошибка добавления канала {channel_username}: {e}")
            return False
