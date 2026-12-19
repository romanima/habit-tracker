from envparse import Env

env = Env()
env.read_envfile()

BOT_TOKEN = env.str("BOT_TOKEN")
DB_USER = env.str("DB_USER")
DB_PASS = env.str("DB_PASS")
DB_NAME = env.str("DB_NAME")
DB_HOST = env.str("DB_HOST", default="localhost")
DB_PORT = env.int("DB_PORT", default=5432)
JWT_SECRET_KEY = env.str("JWT_SECRET_KEY")
TELEGRAM_API_BASE_URL = env.str("TELEGRAM_API_BASE_URL")
