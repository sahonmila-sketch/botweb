import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
SUPER_ADMIN_IDS = [int(id_str) for id_str in os.getenv("SUPER_ADMIN_IDS", "").split(",") if id_str.strip()]
ADMIN_IDS = [int(id_str) for id_str in os.getenv("ADMIN_IDS", "").split(",") if id_str.strip()]

ADMIN_PHONE = os.getenv("ADMIN_PHONE", "+998000000000")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "@admin")
DB_URL = os.getenv("DB_URL", "sqlite+aiosqlite:///concert_bot.db")
