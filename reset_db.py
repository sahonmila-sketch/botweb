import asyncio
from sqlalchemy import text
from database.db import engine

async def reset_db():
    async with engine.begin() as conn:
        print("Barcha jadvallar o'chirilmoqda (CASCADE)...")
        # PostgreSQL uchun CASCADE drop
        await conn.execute(text("DROP TABLE IF EXISTS tickets, seats, rows, concerts, scan_logs CASCADE;"))
        await conn.execute(text("DROP TABLE IF EXISTS alembic_version;"))
        print("Bazaga qayta yaratilmoqda...")
    
    # Endi modellar orqali yaratamiz
    from database.db import init_db
    # Oldin init_db dagi drop_all ni olib tashlagan ma'qul, lekin hozircha turibdi
    await init_db()
    print("Tayyor!")

if __name__ == "__main__":
    asyncio.run(reset_db())
