import os
from dotenv import load_dotenv

# override=True qismi juda muhim, bu xotirada qotib qolgan eski faylni tozalab, yangi .env ni majburan o'qiydi
load_dotenv(override=True)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

# Raqamni aniq butun son (int) qilib olamiz, chunki Telegram ID matn emas, son bo'lishi shart
SUPER_ADMIN_ID = int(os.getenv("SUPER_ADMIN_ID", "0"))

ADMIN_PHONE = os.getenv("ADMIN_PHONE", "+998930005873")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "@Kunash94")
DB_URL = os.getenv("DB_URL", "postgresql+asyncpg://postgres:0309202q@localhost:5432/concert2026")
WEB_APP_URL = "https://inquisitive-unicorn-28031e.netlify.app"

# --- SHPION TEKSHIRUV (Faqat terminalda ko'rinadi) ---
print("\n" + "="*40)
print("🔍 TEKSHIRUV:")
print(f"Mening asl ID raqamim: {SUPER_ADMIN_ID}")
print("="*40 + "\n")