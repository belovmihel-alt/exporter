"""Обработка ошибок и retry логика."""
import asyncio
import functools
import logging
from typing import Callable, Any, Optional, Type, Tuple
from telethon.errors import FloodWaitError, AuthKeyError, SessionPasswordNeededError
from telethon.errors import ServerError, TimedOutError, NetworkError

logger = logging.getLogger("museum_bot.error_handler")


class ErrorHandler:
    """Класс для обработки ошибок с автоматическим повтором."""

    def __init__(
        self,
        max_retries: int = 4,
        base_delay: float = 2.0,
        multiplier: float = 2.0,
        max_delay: float = 60.0
    ):
        """
        Инициализация обработчика ошибок.

        Args:
            max_retries: максимальное количество попыток
            base_delay: базовая задержка между попытками (секунды)
            multiplier: множитель для экспоненциальной задержки
            max_delay: максимальная задержка между попытками (секунды)
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.multiplier = multiplier
        self.max_delay = max_delay

    def get_delay(self, attempt: int) -> float:
        """
        Вычисляет задержку для указанной попытки (exponential backoff).

        Args:
            attempt: номер попытки (начиная с 0)

        Returns:
            Задержка в секундах
        """
        delay = self.base_delay * (self.multiplier ** attempt)
        return min(delay, self.max_delay)

    async def handle_flood_wait(self, error: FloodWaitError) -> None:
        """
        Обрабатывает FloodWaitError от Telegram API.

        Args:
            error: ошибка FloodWait
        """
        wait_time = error.seconds
        logger.warning(f"FloodWaitError: необходимо подождать {wait_time} секунд")
        logger.info(f"Ожидание {wait_time} секунд перед следующей попыткой...")
        await asyncio.sleep(wait_time)

    def retry(
        self,
        exceptions: Tuple[Type[Exception], ...] = (Exception,),
        on_exception: Optional[Callable] = None
    ):
        """
        Декоратор для автоматического повтора функции при ошибках.

        Args:
            exceptions: кортеж классов исключений для обработки
            on_exception: callback функция, вызываемая при ошибке

        Returns:
            Декоратор функции
        """
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs) -> Any:
                last_exception = None

                for attempt in range(self.max_retries):
                    try:
                        return await func(*args, **kwargs)

                    except FloodWaitError as e:
                        # Специальная обработка FloodWait
                        await self.handle_flood_wait(e)
                        last_exception = e
                        continue

                    except exceptions as e:
                        last_exception = e

                        if attempt < self.max_retries - 1:
                            delay = self.get_delay(attempt)
                            logger.warning(
                                f"Ошибка при выполнении {func.__name__}: {e}. "
                                f"Попытка {attempt + 1}/{self.max_retries}. "
                                f"Повтор через {delay:.1f} секунд..."
                            )

                            if on_exception:
                                try:
                                    await on_exception(e, attempt)
                                except Exception as callback_error:
                                    logger.error(f"Ошибка в callback: {callback_error}")

                            await asyncio.sleep(delay)
                        else:
                            logger.error(
                                f"Не удалось выполнить {func.__name__} "
                                f"после {self.max_retries} попыток: {e}"
                            )

                raise last_exception

            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs) -> Any:
                last_exception = None

                for attempt in range(self.max_retries):
                    try:
                        return func(*args, **kwargs)

                    except exceptions as e:
                        last_exception = e

                        if attempt < self.max_retries - 1:
                            delay = self.get_delay(attempt)
                            logger.warning(
                                f"Ошибка при выполнении {func.__name__}: {e}. "
                                f"Попытка {attempt + 1}/{self.max_retries}. "
                                f"Повтор через {delay:.1f} секунд..."
                            )

                            import time
                            time.sleep(delay)
                        else:
                            logger.error(
                                f"Не удалось выполнить {func.__name__} "
                                f"после {self.max_retries} попыток: {e}"
                            )

                raise last_exception

            if asyncio.iscoroutinefunction(func):
                return async_wrapper
            else:
                return sync_wrapper

        return decorator


def handle_telethon_errors(func: Callable) -> Callable:
    """
    Декоратор для обработки специфичных ошибок Telethon.

    Args:
        func: функция для декорирования

    Returns:
        Декорированная функция
    """
    @functools.wraps(func)
    async def wrapper(*args, **kwargs) -> Any:
        try:
            return await func(*args, **kwargs)

        except AuthKeyError as e:
            logger.critical(f"Ошибка авторизации Telethon: {e}")
            logger.critical("Необходимо удалить .session файл и авторизоваться заново")
            raise

        except SessionPasswordNeededError:
            logger.error("Требуется 2FA пароль. Проверьте настройки аккаунта")
            raise

        except (ServerError, TimedOutError, NetworkError) as e:
            logger.warning(f"Сетевая ошибка Telethon: {e}")
            raise

        except Exception as e:
            logger.error(f"Неожиданная ошибка в {func.__name__}: {e}", exc_info=True)
            raise

    return wrapper


# Глобальный экземпляр для удобства
error_handler = ErrorHandler()
