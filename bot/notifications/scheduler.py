import datetime
import logging
import threading
import time

from bot import api_client
from bot.instance import bot

logger = logging.getLogger(__name__)

_sent_today: set[tuple[int, int, str]] = set()  # (telegram_id, habit_id, "YYYY-MM-DD")


def _reminder_loop():
    while True:
        try:
            now = datetime.datetime.now()
            hhmm = now.strftime("%H:%M")
            today = now.date().isoformat()
            for telegram_id in list(api_client._access_tokens.keys()):
                try:
                    habits = api_client.get_habits(telegram_id)
                except Exception:
                    continue
                for habit in habits:
                    if habit.get("is_archived"):
                        continue
                    reminder = habit.get("reminder_time")
                    if not reminder or reminder[:5] != hhmm:
                        continue
                    key = (telegram_id, habit["id"], today)
                    if key in _sent_today:
                        continue
                    _sent_today.add(key)
                    try:
                        bot.send_message(
                            telegram_id,
                            f"⏰ Напоминание: «{habit['name']}».\nОтметить выполнение: /track_habit",
                        )
                    except Exception:
                        logger.warning("Не удалось отправить напоминание chat_id=%s", telegram_id)
        except Exception:
            logger.exception("Ошибка в цикле напоминаний")
        time.sleep(30)


def start_scheduler():
    threading.Thread(target=_reminder_loop, daemon=True).start()
