from bot.instance import bot
from telebot import types

from bot.api_client import InvalidCredentialsError, register_user


@bot.message_handler(commands=["start"])
def handle_start(message: types.Message):
    bot.send_message(
        message.chat.id,
        "Привет! Я бот для трекинга привычек.\n"
        "Придумайте пароль для доступа к сервису (не используйте свой основной):",
    )
    bot.register_next_step_handler(message, process_password)


def process_password(message: types.Message):
    if not message.text:
        bot.send_message(message.chat.id, "Нужен текст, а не вложение. Введите пароль ещё раз:")
        bot.register_next_step_handler(message, process_password)
        return

    password = message.text
    bot.delete_message(message.chat.id, message.message_id)  # пароль не остаётся в чате

    if len(password) < 8:
        bot.send_message(message.chat.id, "Пароль слишком короткий — минимум 8 символов. Попробуйте ещё раз:")
        bot.register_next_step_handler(message, process_password)
        return

    username = message.from_user.username or str(message.from_user.id)
    try:
        register_user(telegram_id=message.from_user.id, username=username, password=password)
    except InvalidCredentialsError:
        bot.send_message(
            message.chat.id,
            "Вы уже зарегистрированы, но пароль не совпадает. Введите ваш пароль от сервиса:",
        )
        bot.register_next_step_handler(message, process_password)
        return
    except Exception:
        bot.send_message(message.chat.id, "Сервис недоступен, попробуйте позже.")
        return

    bot.send_message(
        message.chat.id,
        "Вы зарегистрированы! Доступные команды:\n"
        "/habits — список привычек\n"
        "/add_habit — добавить привычку\n"
        "/edit_habit — редактировать\n"
        "/track_habit — отметить выполнение\n"
        "/habit_stats — статистика\n"
        "/set_reminder — время напоминания",
    )
