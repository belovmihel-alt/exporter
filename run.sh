#!/bin/bash

# Скрипт запуска Telegram-бота для мониторинга упоминаний музея

echo "🏛 Запуск бота мониторинга упоминаний музея..."

# Проверяем наличие Python 3
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 не установлен!"
    exit 1
fi

# Проверяем наличие config.json
if [ ! -f "config.json" ]; then
    echo "❌ Файл config.json не найден!"
    echo "📝 Создайте config.json на основе config.example.json"
    echo ""
    echo "Пример:"
    echo "  cp config.example.json config.json"
    echo "  nano config.json"
    exit 1
fi

# Проверяем наличие виртуального окружения
if [ ! -d "venv" ]; then
    echo "📦 Создание виртуального окружения..."
    python3 -m venv venv

    echo "📥 Установка зависимостей..."
    source venv/bin/activate
    pip install -r requirements.txt
else
    source venv/bin/activate
fi

# Создаем необходимые директории
mkdir -p data logs

# Запускаем бота
echo "🚀 Запуск бота..."
python3 bot.py
