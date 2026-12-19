import datetime

from bot.instance import bot
from telebot import types

from bot.api_client import (
    TokenExpiredError,
    create_habit,
    get_habits,
    get_stats,
    track_completion,
    update_habit,
)


def request_text(message: types.Message, prompt: str, next_handler, **kwargs):
    """Спрашивает у пользователя текст и защищает диалог от вложений."""
    bot.send_message(message.chat.id, prompt)
    bot.register_next_step_handler(message, next_handler, **kwargs)


def validate_step(message: types.Message, next_handler, prompt: str, **kwargs):
    """Возвращает текст сообщения или переспрашивает, если пришло вложение."""
    if not message.text:
        request_text(message, "Нужен текст, а не вложение. " + prompt, next_handler, **kwargs)
        return None
    return message.text


def _ask_habit_number(message: types.Message, prompt: str, next_handler, **kwargs):
    """Показывает нумерованный список привычек и ждёт номер."""
    try:
        habits = [h for h in get_habits(message.from_user.id) if not h.get("is_archived")]
    except TokenExpiredError:
        bot.send_message(message.chat.id, "Сессия истекла. Выполните /start и введите пароль заново.")
        return
    except Exception:
        bot.send_message(message.chat.id, "Сервис недоступен, попробуйте позже.")
        return

    if not habits:
        bot.send_message(message.chat.id, "Пока нет привычек. Добавьте первую: /add_habit")
        return

    lines = [f"{i}. {h.get('name', '?')}" for i, h in enumerate(habits, start=1)]
    bot.send_message(message.chat.id, prompt + "\n\n" + "\n".join(lines) + f"\n\nВведите номер от 1 до {len(habits)}:")
    bot.register_next_step_handler(message, _process_habit_number, habits=habits, next_handler=next_handler, **kwargs)


def _process_habit_number(message: types.Message, habits, next_handler, prompt, **kwargs):
    raw = validate_step(message, _process_habit_number, prompt, habits=habits, next_handler=next_handler, **kwargs)
    if raw is None:
        return
    if not raw.strip().isdigit() or not 1 <= int(raw.strip()) <= len(habits):
        bot.send_message(message.chat.id, f"Введите число от 1 до {len(habits)}:")
        bot.register_next_step_handler(message, _process_habit_number, habits=habits, next_handler=next_handler, **kwargs)
        return
    next_handler(message, habits[int(raw.strip()) - 1], **kwargs)


def _service_error(message: types.Message):
    bot.send_message(message.chat.id, "Сервис недоступен, попробуйте позже.")


# ---------- /habits ----------

@bot.message_handler(commands=["habits"])
def list_habits(message: types.Message):
    try:
        habits = [h for h in get_habits(message.from_user.id) if not h.get("is_archived")]
    except TokenExpiredError:
        bot.send_message(message.chat.id, "Сессия истекла. Выполните /start и введите пароль заново.")
        return
    except Exception:
        _service_error(message)
        return

    if not habits:
        bot.send_message(message.chat.id, "Пока нет ни одной привычки. Добавьте первую: /add_habit")
        return

    lines = []
    for i, habit in enumerate(habits, start=1):
        reminder = habit.get("reminder_time")
        reminder_part = f" · напоминание в {reminder[:5]}" if reminder else ""
        lines.append(f"{i}. {habit.get('name', '?')}{reminder_part}\n   {habit.get('description', '')}")
    bot.send_message(
        message.chat.id,
        "Ваши привычки:\n\n" + "\n".join(lines) + "\n\nОтметить выполнение: /track_habit",
    )


# ---------- /add_habit ----------

@bot.message_handler(commands=["add_habit"])
def add_habit(message: types.Message):
    request_text(message, "Введите название новой привычки:", process_habit_name)


def process_habit_name(message: types.Message):
    habit_name = validate_step(message, process_habit_name, "Введите название новой привычки:")
    if habit_name is None:
        return
    request_text(message, "Введите описание привычки:", process_habit_description, habit_name=habit_name)


def process_habit_description(message: types.Message, habit_name: str):
    description = validate_step(message, process_habit_description, "Введите описание привычки:", habit_name=habit_name)
    if description is None:
        return
    request_text(
        message, "Введите цель и срок (например, «21 день»):",
        process_habit_goal, habit_name=habit_name, description=description,
    )


def process_habit_goal(message: types.Message, habit_name: str, description: str):
    goal = validate_step(
        message, process_habit_goal, "Введите цель и срок (например, «21 день»):",
        habit_name=habit_name, description=description,
    )
    if goal is None:
        return
    request_text(
        message, "Введите время напоминания (ЧЧ:ММ) или «нет»:",
        process_habit_reminder, habit_name=habit_name, description=description, goal=goal,
    )


def process_habit_reminder(message: types.Message, habit_name: str, description: str, goal: str):
    raw_text = validate_step(
        message, process_habit_reminder, "Введите время напоминания (ЧЧ:ММ) или «нет»:",
        habit_name=habit_name, description=description, goal=goal,
    )
    if raw_text is None:
        return

    if raw_text.strip().lower() == "нет":
        reminder_time = None
    else:
        try:
            reminder_time = datetime.datetime.strptime(raw_text.strip(), "%H:%M").time()
        except ValueError:
            request_text(
                message, "Не понял формат. Введите время как ЧЧ:ММ, например 09:30, или «нет»:",
                process_habit_reminder, habit_name=habit_name, description=description, goal=goal,
            )
            return

    create_habit(
        telegram_id=message.from_user.id,
        name=habit_name,
        description=description,
        goal=goal,
        reminder_time=reminder_time.isoformat() if reminder_time else None,
    )
    bot.send_message(message.chat.id, f"Привычка «{habit_name}» добавлена!")


# ---------- /track_habit ----------

@bot.message_handler(commands=["track_habit"])
def track_habit(message: types.Message):
    _ask_habit_number(message, "Какую привычку отметить выполненной?", process_track_confirm)


def process_track_confirm(message: types.Message, habit: dict):
    try:
        track_completion(message.from_user.id, habit["id"], True)
    except TokenExpiredError:
        bot.send_message(message.chat.id, "Сессия истекла. Выполните /start и введите пароль заново.")
        return
    except Exception:
        _service_error(message)
        return
    bot.send_message(message.chat.id, f"«{habit['name']}» — выполнено на сегодня")


# ---------- /habit_stats ----------

@bot.message_handler(commands=["habit_stats"])
def habit_stats(message: types.Message):
    try:
        stats = get_stats(message.from_user.id)
    except TokenExpiredError:
        bot.send_message(message.chat.id, "Сессия истекла. Выполните /start и введите пароль заново.")
        return
    except Exception:
        _service_error(message)
        return

    if not stats:
        bot.send_message(message.chat.id, "Пока нет привычек — статистики тоже нет. Начните с /add_habit")
        return

    lines = [
        f"«{s['name']}»: за 30 дней — {s['completed_last_30']}, всего — {s['total_completed']}, "
        f"текущая серия — {s['streak']} дн."
        for s in stats
    ]
    bot.send_message(message.chat.id, "Ваша статистика:\n\n" + "\n".join(lines))


# ---------- /set_reminder ----------

@bot.message_handler(commands=["set_reminder"])
def set_reminder(message: types.Message):
    _ask_habit_number(message, "Для какой привычки задать напоминание?", process_reminder_time)


def process_reminder_time(message: types.Message, habit: dict):
    request_text(message, "Введите время (ЧЧ:ММ) или «нет»:", process_reminder_time_value, habit=habit)


def process_reminder_time_value(message: types.Message, habit: dict):
    raw = validate_step(message, process_reminder_time_value, "Введите время (ЧЧ:ММ) или «нет»:", habit=habit)
    if raw is None:
        return

    if raw.strip().lower() == "нет":
        new_time = None
    else:
        try:
            new_time = datetime.datetime.strptime(raw.strip(), "%H:%M").time()
        except ValueError:
            request_text(message, "Не понял формат. Введите ЧЧ:ММ, например 09:30, или «нет»:",
                         process_reminder_time_value, habit=habit)
            return

    try:
        update_habit(message.from_user.id, habit["id"],
                     reminder_time=new_time.isoformat() if new_time else None)
    except TokenExpiredError:
        bot.send_message(message.chat.id, "Сессия истекла. Выполните /start и введите пароль заново.")
        return
    except Exception:
        _service_error(message)
        return

    if new_time:
        bot.send_message(message.chat.id, f"Напоминание для «{habit['name']}» установлено на {new_time.strftime('%H:%M')} ⏰")
    else:
        bot.send_message(message.chat.id, f"Напоминание для «{habit['name']}» выключено.")


# ---------- /edit_habit ----------

EDIT_FIELDS = {
    "1": ("name", "Введите новое название:"),
    "2": ("description", "Введите новое описание:"),
    "3": ("goal", "Введите новую цель и срок:"),
}


@bot.message_handler(commands=["edit_habit"])
def edit_habit(message: types.Message):
    _ask_habit_number(message, "Какую привычку редактировать?", process_edit_field)


def process_edit_field(message: types.Message, habit: dict):
    bot.send_message(message.chat.id, f"Что изменить в «{habit['name']}»?\n1 — название\n2 — описание\n3 — цель")
    bot.register_next_step_handler(message, process_edit_value, habit=habit)


def process_edit_value(message: types.Message, habit: dict):
    raw = validate_step(message, process_edit_value, "Введите 1, 2 или 3:", habit=habit)
    if raw is None:
        return
    field = EDIT_FIELDS.get(raw.strip())
    if not field:
        bot.send_message(message.chat.id, "Введите 1, 2 или 3:")
        bot.register_next_step_handler(message, process_edit_value, habit=habit)
        return

    field_name, prompt = field

    def save_new_value(msg: types.Message, h: dict, fld: str):
        value = validate_step(msg, save_new_value, prompt, h=h, fld=fld)
        if value is None:
            return
        try:
            update_habit(msg.from_user.id, h["id"], **{fld: value})
        except TokenExpiredError:
            bot.send_message(msg.chat.id, "Сессия истекла. Выполните /start и введите пароль заново.")
            return
        except Exception:
            _service_error(msg)
            return
        bot.send_message(msg.chat.id, f"«{h['name']}» обновлено")

    request_text(message, prompt, save_new_value, habit=habit, fld=field_name)
