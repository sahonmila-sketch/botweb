import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiohttp import web
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from config import BOT_TOKEN
from database.db import init_db, async_session
from database.models import Ticket, Seat, Row, Concert
from handlers import admin, user

# --- XAVFSIZLIK SOZLAMALARI (CORS) ---
# Brauzer va Ngrok cheklovlarini olib tashlash uchun kerak
CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, ngrok-skip-browser-warning, Accept",
}

# --- WEB HANDLERLAR (API) ---

async def handle_index(request):
    """403 xatosini yo'qotish uchun asosiy sahifa"""
    return web.Response(text="Server muvaffaqiyatli ishlayapti! Ngrok ulangan.", status=200)

async def handle_options(request):
    """Brauzerning tekshiruv so'rovlariga javob berish"""
    return web.Response(headers=CORS_HEADERS)

async def handle_verify(request):
    """QR kodni tekshirish (GET so'rovi)"""
    qr = request.query.get('qr')
    async with async_session() as session:
        # Chiptani bazadan qidiramiz
        res = await session.execute(
            select(Ticket)
            .options(selectinload(Ticket.seat).selectinload(Seat.row))
            .where(Ticket.qr_code == qr)
        )
        ticket = res.scalar_one_or_none()
        
        # 1. Chipta mavjudligini tekshirish
        if not ticket:
            return web.json_response(
                {'success': False, 'message': 'Soxta QR code! Bunday chipta yo`q.'}, 
                headers=CORS_HEADERS
            )
            
        # 2. Ishlatilganligini tekshirish
        if ticket.is_used:
            return web.json_response(
                {'success': False, 'message': 'DIQQAT! Bu chipta avval ishlatilgan!'}, 
                headers=CORS_HEADERS
            )
            
        # 3. Muvaffaqiyatli javob
        return web.json_response({
            'success': True,
            'name': ticket.seat.booked_by_name,
            'row': ticket.seat.row.number,
            'seat': ticket.seat.number,
            'time': ticket.created_at.strftime("%Y-%m-%d %H:%M")
        }, headers=CORS_HEADERS)

async def handle_confirm(request):
    """Chiptani ishlatilgan deb belgilash (POST so'rovi)"""
    qr = request.query.get('qr')
    async with async_session() as session:
        # Chiptani bazada qulflash (bir vaqtda ikki kishi skaner qilmasligi uchun)
        res = await session.execute(
            select(Ticket)
            .where(Ticket.qr_code == qr)
            .with_for_update() 
        )
        ticket = res.scalar_one_or_none()
        
        if ticket:
            if not ticket.is_used:
                ticket.is_used = True
                await session.commit()
                return web.json_response({'success': True}, headers=CORS_HEADERS)
            else:
                return web.json_response(
                    {'success': False, 'message': 'Bu chipta allaqachon ishlatib bo`lingan!'}, 
                    headers=CORS_HEADERS
                )
                
        return web.json_response({'success': False, 'message': 'Chipta topilmadi!'}, headers=CORS_HEADERS)

# --- ASOSIY ISHGA TUSHIRISH FUNKSIYASI ---

async def main():
    # Logging sozlash
    logging.basicConfig(level=logging.INFO)
    
    # Ma'lumotlar bazasini tayyorlash
    await init_db()
    
    # Bot va Dispatcher obyektlarini yaratish
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    
    # Handlerlarni (routerlarni) ulash
    dp.include_router(admin.router)
    dp.include_router(user.router)
    
    # Web ilovani sozlash
    app = web.Application()
    
    # Yo'nalishlarni (Routelar) belgilash
    app.router.add_get('/', handle_index)  # Asosiy sahifa
    app.router.add_options('/api/verify', handle_options)
    app.router.add_get('/api/verify', handle_verify)
    app.router.add_options('/api/confirm', handle_options)
    app.router.add_post('/api/confirm', handle_confirm)
    
    # Web-dizayn fayllari uchun static yo'l
    app.router.add_static('/web_files', 'web/') 
    
    # Web serverni ishga tushirish (Port 8080)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', 8080)
    await site.start()
    
    print("--- SERVER VA BOT ISHGA TUSHDI ---")
    print("API Manzili: http://localhost:8080")
    
    # Botni polling rejimida ishga tushirish
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nDastur to'xtatildi.")