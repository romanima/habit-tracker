# Habit Tracker

Телеграм-бот и REST API для трекинга привычек: регистрация по паролю,
ведение списка привычек, отметки выполнения, статистика и напоминания.

## Возможности

- Регистрация пользователя через Telegram-бота (пароль от 8 символов, не сохраняется в чате)
- JWT-авторизация: бот хранит токен доступа в своей памяти
- Добавление привычек: название, описание, цель и срок, время напоминания
- Отметка выполнения за день (`/track_habit`) с защитой от дублей
- Статистика за 30 дней: общее число выполнений и текущая серия дней
- Редактирование привычки (`/edit_habit`) и управление напоминаниями (`/set_reminder`)
- Фоновый планировщик напоминаний внутри процесса бота

## Стек

- **Backend:** Python 3.9, FastAPI, Pydantic v2, SQLAlchemy 2.0, JWT (OAuth2 Password flow)
- **Бот:** pyTelegramBotAPI (telebot), requests
- **БД:** PostgreSQL (SQLAlchemy ORM, драйвер psycopg2)

## Структура проекта

habit-tracker/ ├── api/ # FastAPI-приложение │ ├── database.py # подключение и сессии SQLAlchemy │ ├── models.py # ORM-модели: User, Habit, Completion │ ├── schemas.py # Pydantic-схемы запросов и ответов │ ├── security.py # хэширование паролей и выпуск JWT │ ├── dependencies.py # get_current_active_auth_user и прочее │ └── routers/ # маршруты: auth, habits ├── bot/ # Telegram-бот │ ├── main.py # точка запуска: поллинг + планировщик │ ├── instance.py # единственный экземпляр TeleBot │ ├── config.py # чтение переменных окружения │ ├── api_client.py # HTTP-клиент к REST API │ ├── handlers/ # команды бота: start, habits │ └── notifications/ # планировщик напоминаний └── requirements.txt

text

## Быстрый старт

### 1. Окружение

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
2. Переменные окружения
Создайте файл .env в корне проекта:

text
BOT_TOKEN=<токен бота из @BotFather>
TELEGRAM_API_BASE_URL=http://127.0.0.1:8000
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=habit_tracker
DB_USER=<пользователь PostgreSQL>
DB_PASS=<пароль PostgreSQL>
Токен бота: напишите @BotFather команду /newbot, следуйте инструкциям и скопируйте выданный токен.

3. Инициализация БД
Таблицы создаются один раз перед первым запуском (в активированном venv):

bash
python -c "from api.database import engine; from api.models import Base; Base.metadata.create_all(engine)"
Команда создаст таблицы users, habits и completions. Повторный запуск безопасен: существующие таблицы не трогаются.

4. Запуск API
bash
uvicorn api.main:app --reload --port 8000
Swagger-документация: 127.0.0.1

5. Запуск бота (в отдельном терминале)
bash
python -m bot.main
Команды бота
Команда	Действие
/start	Регистрация или вход (запрашивает пароль)
/habits	Список привычек
/add_habit	Добавить привычку (диалог из 4 шагов)
/edit_habit	Редактировать название, описание или цель
/track_habit	Отметить выполнение привычки за сегодня
/habit_stats	Статистика: выполнений за 30 дней, всего и серия
/set_reminder	Задать или выключить время напоминания
API
Метод	Путь	Описание
POST	/auth/register	Регистрация, выдача JWT
POST	/auth/token	Вход по логину и паролю
GET	/user/me/habits	Список привычек пользователя
POST	/user/me/habits	Создание привычки
PATCH	/user/me/habits/{habit_id}	Частичное обновление привычки
POST	/user/me/habits/{habit_id}/completions	Отметка выполнения за день
GET	/user/me/habits/stats	Статистика по привычкам
Все эндпоинты, кроме регистрации и входа, требуют заголовок Authorization: Bearer <token>.

Известные ограничения
Напоминания сравниваются с локальным временем процесса бота — при переносе на сервер с другим часовым поясом время нужно учитывать.
Токены доступа хранятся в памяти процесса бота: после перезапуска пользователю потребуется войти заново через /start.
Регистрация возможна только один раз на один Telegram-аккаунт; повторный /start выполняет вход.