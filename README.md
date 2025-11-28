# 🏛 Telegram-бот мониторинга упоминаний музея

Автоматический бот для отслеживания всех упоминаний музея в Telegram-каналах с использованием Telethon и aiogram.

## 📋 Описание

Этот бот позволяет:
- 🔍 Отслеживать ВСЕ упоминания по ключевым словам во всех доступных Telegram-каналах
- 📢 Мониторить как все публичные каналы, так и конкретный список каналов
- 💾 Сохранять все найденные упоминания в базу данных SQLite
- 📊 Просматривать статистику и экспортировать данные в CSV
- ⚙️ Легко управлять ключевыми словами и каналами через удобное меню
- 🔔 Получать мгновенные уведомления о новых упоминаниях

## 🚀 Быстрый старт

### 1. Предварительные требования

- Python 3.8 или выше
- Telegram аккаунт (для Telethon)
- API credentials от Telegram

### 2. Получение API credentials

1. Перейдите на [my.telegram.org](https://my.telegram.org)
2. Войдите с вашим номером телефона
3. Перейдите в "API development tools"
4. Создайте новое приложение
5. Сохраните `api_id` и `api_hash`

### 3. Создание Telegram-бота

1. Напишите [@BotFather](https://t.me/BotFather)
2. Отправьте команду `/newbot`
3. Следуйте инструкциям
4. Сохраните полученный `bot_token`

### 4. Установка

```bash
# Клонируйте репозиторий
git clone <repository_url>
cd exporter

# Создайте виртуальное окружение
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows

# Установите зависимости
pip install -r requirements.txt
```

### 5. Конфигурация

Скопируйте пример конфигурации и заполните его:

```bash
cp config.example.json config.json
```

Отредактируйте `config.json`:

```json
{
  "telegram": {
    "api_id": "YOUR_API_ID",           // Ваш API ID от my.telegram.org
    "api_hash": "YOUR_API_HASH",       // Ваш API Hash
    "bot_token": "YOUR_BOT_TOKEN",     // Токен от @BotFather
    "admin_id": 123456789,             // Ваш Telegram ID
    "phone": "+79991234567"            // Ваш номер телефона
  },
  "monitoring": {
    "check_interval": 300,             // Интервал проверки (секунды)
    "search_mode": "auto",             // "auto" или "manual"
    "max_channels": 100,
    "flood_wait_multiplier": 1.5,
    "max_retries": 4,
    "batch_size": 10
  },
  "keywords": [
    "Национальный музей РТ",
    "Нацмузей РТ",
    "музей Татарстана"
  ],
  "channels": [],
  "database": {
    "type": "sqlite",
    "path": "data/mentions.db"
  },
  "logging": {
    "level": "INFO",
    "file": "logs/bot.log"
  }
}
```

### 6. Узнайте свой Telegram ID

Для получения `admin_id`:
1. Напишите боту [@userinfobot](https://t.me/userinfobot)
2. Скопируйте ваш ID
3. Вставьте в `config.json` в поле `admin_id`

### 7. Запуск

```bash
python bot.py
```

При первом запуске Telethon попросит:
1. Подтвердить номер телефона (код из SMS/Telegram)
2. Ввести двухфакторную аутентификацию (если включена)

После успешной авторизации бот начнет работу!

## 📱 Команды бота

### Основные команды

- `/start` - Запуск бота и показ главного меню
- `/help` - Справка по всем командам
- `/status` - Текущий статус мониторинга

### Управление ключевыми словами

- `/keywords` - Показать все ключевые слова
- Добавление/удаление через интерактивное меню

### Управление каналами

- `/channels` - Показать все отслеживаемые каналы
- Добавление/удаление через интерактивное меню

### Экспорт данных

- `/export` - Экспортировать все упоминания в CSV

## 🎯 Режимы работы

### Автоматический режим (`search_mode: "auto"`)

Бот автоматически ищет упоминания во всех доступных публичных каналах:
- Использует глобальный поиск Telegram
- Мониторит новые сообщения в реальном времени
- Охватывает максимальное количество каналов

### Ручной режим (`search_mode: "manual"`)

Бот отслеживает только указанные вами каналы:
- Добавляйте каналы через команду `/channels`
- Более быстрая и точная проверка
- Меньше нагрузка на API

## 📊 Структура проекта

```
exporter/
├── bot.py                      # Главный файл приложения
├── database.py                 # Работа с базой данных
├── telethon_client.py          # Telethon клиент для мониторинга
├── config.example.json         # Пример конфигурации
├── config.json                 # Ваша конфигурация (создается вами)
├── requirements.txt            # Зависимости Python
├── handlers/                   # Обработчики команд бота
│   ├── __init__.py
│   ├── menu.py                # Главное меню
│   ├── keywords.py            # Управление ключевыми словами
│   ├── channels.py            # Управление каналами
│   └── monitoring.py          # Управление мониторингом
├── utils/                      # Вспомогательные модули
│   ├── __init__.py
│   ├── filters.py             # Фильтры для поиска
│   ├── error_handler.py       # Обработка ошибок
│   ├── logging.py             # Настройка логирования
│   └── helpers.py             # Вспомогательные функции
├── data/                       # База данных (создается автоматически)
│   └── mentions.db
└── logs/                       # Логи (создается автоматически)
    └── bot.log
```

## 🐳 Docker (опционально)

Для развертывания через Docker:

```bash
# Сборка образа
docker-compose build

# Запуск
docker-compose up -d

# Просмотр логов
docker-compose logs -f

# Остановка
docker-compose down
```

## 🔧 Настройка на VPS (Debian/Ubuntu)

### 1. Подключитесь к серверу

```bash
ssh user@your-server-ip
```

### 2. Установите зависимости

```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv git
```

### 3. Клонируйте и настройте

```bash
git clone <repository_url>
cd exporter
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp config.example.json config.json
nano config.json  # Отредактируйте конфигурацию
```

### 4. Создайте systemd service

```bash
sudo nano /etc/systemd/system/museum-bot.service
```

Содержимое файла:

```ini
[Unit]
Description=Museum Telegram Bot
After=network.target

[Service]
Type=simple
User=your-username
WorkingDirectory=/home/your-username/exporter
Environment="PATH=/home/your-username/exporter/venv/bin"
ExecStart=/home/your-username/exporter/venv/bin/python bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 5. Запустите сервис

```bash
sudo systemctl daemon-reload
sudo systemctl enable museum-bot
sudo systemctl start museum-bot
sudo systemctl status museum-bot
```

### 6. Просмотр логов

```bash
# Логи systemd
sudo journalctl -u museum-bot -f

# Логи приложения
tail -f logs/bot.log
```

## 🛠 Обработка ошибок

Бот включает надежную систему обработки ошибок:

- ✅ Автоматический реконнект при потере соединения
- ✅ Exponential backoff для повторных попыток
- ✅ Обработка FloodWait от Telegram API
- ✅ Логирование всех ошибок
- ✅ Уведомления админа о критических ошибках

## 📝 База данных

### Таблицы

1. **mentions** - Все найденные упоминания
2. **channels** - Отслеживаемые каналы
3. **keywords** - Ключевые слова (опционально)
4. **statistics** - Статистика по дням

### Бэкап базы данных

```bash
# Создать бэкап
cp data/mentions.db data/mentions_backup_$(date +%Y%m%d).db

# Автоматический бэкап (добавьте в crontab)
0 2 * * * cp /path/to/exporter/data/mentions.db /path/to/backups/mentions_$(date +\%Y\%m\%d).db
```

## 🚨 Важные замечания

### Ограничения Telegram API

- Соблюдайте лимиты Telegram API
- FloodWait обрабатывается автоматически
- Не спамьте запросами
- Используйте разумные интервалы проверки

### Безопасность

- ⚠️ **Никогда** не публикуйте `config.json` в открытом доступе
- ⚠️ Файл `.session` содержит данные авторизации - храните его в секрете
- ⚠️ Добавьте `config.json` и `*.session` в `.gitignore`

### Производительность

- При большом количестве каналов используйте батчинг
- Настройте `check_interval` в зависимости от нагрузки
- Мониторьте использование памяти и CPU

## 🤝 Поддержка

Если у вас возникли проблемы:

1. Проверьте логи: `tail -f logs/bot.log`
2. Убедитесь, что конфигурация верна
3. Проверьте, что все API credentials правильные
4. Убедитесь, что бот имеет доступ к каналам

## 📄 Лицензия

MIT License

## 🎉 Готово!

Ваш бот готов к работе. Напишите ему `/start` и начните мониторинг!

Бот будет:
- 🔍 Искать упоминания по вашим ключевым словам
- 💾 Сохранять их в базу данных
- 🔔 Уведомлять вас о новых упоминаниях
- 📊 Предоставлять статистику и экспорт данных
