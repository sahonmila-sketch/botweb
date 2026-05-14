import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiohttp import web
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload

from config import BOT_TOKEN
from database.db import init_db, async_session
from database.models import Ticket, Seat, Row, Concert
from handlers import admin, user

async def main():
    # Logging
    logging.basicConfig(level=logging.INFO)
    
    # Initialize DB
    await init_db()
    
    # Bot and Dispatcher
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    
    # Register routers
    dp.include_router(admin.router)
    dp.include_router(user.router)
    
    # Web API for Scanner
    app = web.Application()
    app.router.add_get('/api/verify', handle_verify)
    app.router.add_post('/api/confirm', handle_confirm)
    app.router.add_static('/', 'web/') # Serve scanner UI
    
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', 8080)
    await site.start()
    
    # Start polling
    print("Bot and Web Service are running...")
    await dp.start_polling(bot)

async def handle_verify(request):
    qr = request.query.get('qr')
    async with async_session() as session:
        res = await session.execute(
            select(Ticket)
            .options(selectinload(Ticket.seat).selectinload(Seat.row))
            .where(Ticket.qr_code == qr)
        )
        ticket = res.scalar_one_or_none()
        
        if not ticket:
            return web.json_response({'success': False, 'message': 'Soxta QR code'})
        if ticket.is_used:
            return web.json_response({'success': False, 'message': 'Bu QR code skanerlangan'})
            
        return web.json_response({
            'success': True,
            'name': ticket.seat.booked_by_name,
            'row': ticket.seat.row.number,
            'seat': ticket.seat.number,
            'time': ticket.created_at.strftime("%Y-%m-%d %H:%M")
        })

async def handle_confirm(request):
    qr = request.query.get('qr')
    async with async_session() as session:
        res = await session.execute(select(Ticket).where(Ticket.qr_code == qr))
        ticket = res.scalar_one_or_none()
        if ticket and not ticket.is_used:
            ticket.is_used = True
            await session.commit()
            return web.json_response({'success': True})
        return web.json_response({'success': False, 'message': 'Xato'})

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot stopped.")
