import logging

from bot.instance import bot

from bot.handlers import start
from bot.handlers import habits
from bot.notifications.scheduler import start_scheduler


@bot.message_handler(func=lambda m: True)
def debug_all(message):
    logging.info(f"Пришло сообщение: {message.text!r} от chat_id={message.chat.id}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    logging.info("Бот запущен")
    start_scheduler()
    bot.infinity_polling(skip_pending=True)
