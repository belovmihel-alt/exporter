"""Контекст приложения для избежания циклических импортов."""
from typing import Optional
from database import Database
from telethon_client import TelethonMonitor
from aiogram import Bot


class AppContext:
    """Глобальный контекст приложения."""

    def __init__(self):
        self.db: Optional[Database] = None
        self.telethon_monitor: Optional[TelethonMonitor] = None
        self.bot: Optional[Bot] = None
        self.config: Optional[dict] = None

    def set_db(self, db: Database):
        """Устанавливает базу данных."""
        self.db = db

    def set_telethon_monitor(self, monitor: TelethonMonitor):
        """Устанавливает Telethon монитор."""
        self.telethon_monitor = monitor

    def set_bot(self, bot: Bot):
        """Устанавливает бота."""
        self.bot = bot

    def set_config(self, config: dict):
        """Устанавливает конфигурацию."""
        self.config = config


# Глобальный экземпляр контекста
app_context = AppContext()
