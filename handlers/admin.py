from aiogram import Router, F, types
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, PhotoSize
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
import uuid

from config import ADMIN_IDS
from database.db import async_session
from database.models import Concert, Row, Seat, Ticket
from keyboards.admin_kb import get_admin_main_kb, get_back_kb, get_cancel_back_kb
from utils.ticket_gen import generate_ticket

router = Router()

class AdminStates(StatesGroup):
    # Concert Info
    waiting_for_photo = State()
    waiting_for_name = State()
    waiting_for_day = State()
    waiting_for_month = State()
    waiting_for_year = State()
    waiting_for_time = State()
    waiting_for_hall_photo = State()
    
    # Adding Tickets
    waiting_for_rows_count = State()
    waiting_for_row_price = State()
    waiting_for_row_seats = State()
    
    # Selling
    waiting_for_sell_row = State()
    waiting_for_sell_seat = State()
    waiting_for_sell_name = State()

def is_admin(message: Message):
    return message.from_user.id in ADMIN_IDS

@router.message(Command("start"), F.from_user.id.in_(ADMIN_IDS))
async def admin_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Xush kelibsiz Admin! Kerakli bo'limni tanlang:", reply_markup=get_admin_main_kb())

@router.callback_query(F.data == "admin_main")
async def admin_main_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("Kerakli bo'limni tanlang:", reply_markup=get_admin_main_kb())
    await callback.message.delete()

# --- Concert Info Flow ---
@router.callback_query(F.data == "admin_concert_info")
async def start_concert_info(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_photo)
    await callback.message.answer("Konsert reklama fotosini yuboring:", reply_markup=get_back_kb("admin_main"))
    await callback.message.delete()

@router.message(AdminStates.waiting_for_photo, F.photo)
async def process_photo(message: Message, state: FSMContext):
    await state.update_data(photo_id=message.photo[-1].file_id)
    await state.set_state(AdminStates.waiting_for_name)
    await message.answer("Konsert nomini kiriting:", reply_markup=get_back_kb("back_to_photo"))

@router.callback_query(F.data == "back_to_photo")
async def back_to_photo(callback: CallbackQuery, state: FSMContext):
    await start_concert_info(callback, state)

@router.message(AdminStates.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(AdminStates.waiting_for_day)
    await message.answer("Konsert kunini kiriting (masalan: 15):", reply_markup=get_back_kb("admin_concert_info"))

@router.message(AdminStates.waiting_for_day)
async def process_day(message: Message, state: FSMContext):
    await state.update_data(day=message.text)
    await state.set_state(AdminStates.waiting_for_month)
    await message.answer("Konsert oyini kiriting (masalan: May):", reply_markup=get_back_kb("back_to_name"))

@router.callback_query(F.data == "back_to_name")
async def back_to_name(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_name)
    await callback.message.edit_text("Konsert nomini kiriting:", reply_markup=get_back_kb("back_to_photo"))

@router.message(AdminStates.waiting_for_month)
async def process_month(message: Message, state: FSMContext):
    await state.update_data(month=message.text)
    await state.set_state(AdminStates.waiting_for_year)
    await message.answer("Konsert yilini kiriting (masalan: 2024):", reply_markup=get_back_kb("admin_concert_info"))

@router.message(AdminStates.waiting_for_year)
async def process_year(message: Message, state: FSMContext):
    await state.update_data(year=message.text)
    await state.set_state(AdminStates.waiting_for_time)
    await message.answer("Konsert soatini kiriting (masalan: 19:00):", reply_markup=get_back_kb("admin_concert_info"))

@router.message(AdminStates.waiting_for_time)
async def process_time(message: Message, state: FSMContext):
    await state.update_data(time=message.text)
    await state.set_state(AdminStates.waiting_for_hall_photo)
    await message.answer("Konsert zalini suratini yuboring:", reply_markup=get_back_kb("admin_concert_info"))

@router.message(AdminStates.waiting_for_hall_photo, F.photo)
async def process_hall_photo(message: Message, state: FSMContext):
    data = await state.get_data()
    hall_photo_id = message.photo[-1].file_id
    
    async with async_session() as session:
        # If no concert, create one
        res = await session.execute(select(Concert))
        concert = res.scalar_one_or_none()
        if not concert:
            concert = Concert(
                name=data['name'],
                photo_id=data['photo_id'],
                hall_photo_id=hall_photo_id,
                day=data['day'],
                month=data['month'],
                year=data['year'],
                time=data['time']
            )
            session.add(concert)
        else:
            concert.name = data['name']
            concert.photo_id = data['photo_id']
            concert.hall_photo_id = hall_photo_id
            concert.day = data['day']
            concert.month = data['month']
            concert.year = data['year']
            concert.time = data['time']
        
        await session.commit()
    
    await message.answer("Konsert ma'lumotlari saqlandi!", reply_markup=get_admin_main_kb())
    await state.clear()

# --- Adding Tickets Flow ---
@router.callback_query(F.data == "admin_add_tickets")
async def start_add_tickets(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_rows_count)
    await callback.message.answer("Nechta qator borligini kiriting:", reply_markup=get_back_kb("admin_main"))
    await callback.message.delete()

@router.message(AdminStates.waiting_for_rows_count)
async def process_rows_count(message: Message, state: FSMContext):
    try:
        count = int(message.text)
        await state.update_data(total_rows=count, current_row=1, row_data=[])
        await state.set_state(AdminStates.waiting_for_row_price)
        await message.answer(f"1-qator narxini kiriting:", reply_markup=get_cancel_back_kb("admin_add_tickets"))
    except:
        await message.answer("Iltimos faqat raqam kiriting!")

@router.message(AdminStates.waiting_for_row_price)
async def process_row_price(message: Message, state: FSMContext):
    try:
        price = float(message.text)
        data = await state.get_data()
        current_row = data['current_row']
        await state.update_data(current_price=price)
        await state.set_state(AdminStates.waiting_for_row_seats)
        await message.answer(f"{current_row}-qatorda nechta joy borligini kiriting:", reply_markup=get_cancel_back_kb("admin_add_tickets"))
    except:
        await message.answer("Iltimos narxni to'g'ri kiriting!")

@router.message(AdminStates.waiting_for_row_seats)
async def process_row_seats(message: Message, state: FSMContext):
    try:
        seats_count = int(message.text)
        data = await state.get_data()
        current_row = data['current_row']
        total_rows = data['total_rows']
        row_price = data['current_price']
        
        row_data = data.get('row_data', [])
        row_data.append({'number': current_row, 'price': row_price, 'seats': seats_count})
        
        if current_row < total_rows:
            await state.update_data(current_row=current_row + 1, row_data=row_data)
            await state.set_state(AdminStates.waiting_for_row_price)
            await message.answer(f"{current_row + 1}-qator narxini kiriting:", reply_markup=get_cancel_back_kb("admin_add_tickets"))
        else:
            # Save all to DB
            async with async_session() as session:
                for rd in row_data:
                    db_row = Row(number=rd['number'], price=rd['price'], total_seats=rd['seats'])
                    session.add(db_row)
                    await session.flush()
                    for i in range(1, rd['seats'] + 1):
                        seat = Seat(row_id=db_row.id, number=i)
                        session.add(seat)
                await session.commit()
            await message.answer("Barcha qatorlar va joylar saqlandi!", reply_markup=get_admin_main_kb())
            await state.clear()
    except:
        await message.answer("Iltimos joylar sonini to'g'ri kiriting!")

# --- Selling Ticket Flow ---
@router.callback_query(F.data == "admin_sell_ticket")
async def start_sell_ticket(callback: CallbackQuery, state: FSMContext):
    async with async_session() as session:
        res = await session.execute(select(Row))
        rows = res.scalars().all()
    
    if not rows:
        await callback.answer("Hali qatorlar kiritilmagan!", show_alert=True)
        return
        
    kb = InlineKeyboardMarkup(inline_keyboard=[])
    for row in rows:
        kb.inline_keyboard.append([InlineKeyboardButton(text=f"{row.number}-qator", callback_data=f"sell_row_{row.id}")])
    kb.inline_keyboard.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin_main")])
    
    await callback.message.answer("Qatorni tanlang:", reply_markup=kb)
    await callback.message.delete()

@router.callback_query(F.data.startswith("sell_row_"))
async def process_sell_row(callback: CallbackQuery, state: FSMContext):
    row_id = int(callback.data.split("_")[-1])
    async with async_session() as session:
        res = await session.execute(select(Seat).where(Seat.row_id == row_id).order_by(Seat.number))
        seats = res.scalars().all()
    
    if not seats:
        await callback.answer("Bu qatorda joylar topilmadi!", show_alert=True)
        return
    
    kb = InlineKeyboardMarkup(inline_keyboard=[])
    row_btns = []
    for seat in seats:
        status = "🔴" if seat.is_booked else "🟢"
        cb_data = f"sell_seat_{seat.id}" if not seat.is_booked else f"seat_info_{seat.id}"
        row_btns.append(InlineKeyboardButton(text=f"{status} {seat.number}", callback_data=cb_data))
        
        if len(row_btns) == 5:
            kb.inline_keyboard.append(row_btns)
            row_btns = []
    if row_btns:
        kb.inline_keyboard.append(row_btns)
    
    kb.inline_keyboard.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin_sell_ticket")])
    try:
        await callback.message.edit_text(f"Joylarni tanlang:\n🟢 - Bo'sh | 🔴 - Band", reply_markup=kb)
    except:
        pass

@router.callback_query(F.data.startswith("seat_info_"))
async def process_seat_info(callback: CallbackQuery):
    seat_id = int(callback.data.split("_")[-1])
    async with async_session() as session:
        res = await session.execute(select(Seat).where(Seat.id == seat_id))
        seat = res.scalar_one()
    
    await callback.answer(f"Bu joy band!\nEgasi: {seat.booked_by_name}", show_alert=True)

@router.callback_query(F.data.startswith("sell_seat_"))
async def process_sell_seat(callback: CallbackQuery, state: FSMContext):
    seat_id = int(callback.data.split("_")[-1])
    await state.update_data(sell_seat_id=seat_id)
    await state.set_state(AdminStates.waiting_for_sell_name)
    await callback.message.edit_text("Foydalanuvchi ism familiyasini kiriting:", reply_markup=get_back_kb("admin_sell_ticket"))

@router.message(AdminStates.waiting_for_sell_name)
async def process_sell_name(message: Message, state: FSMContext):
    data = await state.get_data()
    seat_id = data['sell_seat_id']
    user_name = message.text
    
    async with async_session() as session:
        res = await session.execute(select(Seat).options(selectinload(Seat.row)).where(Seat.id == seat_id))
        seat = res.scalar_one()
        
        res_c = await session.execute(select(Concert))
        concert = res_c.scalar_one()
        
        seat.is_booked = True
        seat.booked_by_name = user_name
        
        qr_code = str(uuid.uuid4())
        ticket = Ticket(seat_id=seat.id, qr_code=qr_code)
        session.add(ticket)
        await session.commit()
    
    # Generate Ticket Image
    ticket_img = generate_ticket(
        concert_name=concert.name,
        row=seat.row.number,
        seat=seat.number,
        user_name=user_name,
        concert_time=f"{concert.day} {concert.month} {concert.time}",
        qr_data=qr_code
    )
    
    await message.answer_photo(
        photo=types.BufferedInputFile(ticket_img.getvalue(), filename="ticket.png"),
        caption=f"Chipta tayyor!\n\nIsm: {user_name}\nQator: {seat.row.number}\nJoy: {seat.number}",
        reply_markup=get_admin_main_kb()
    )
    await state.clear()

# --- Statistics Flow ---
@router.callback_query(F.data == "admin_stats")
async def process_stats(callback: CallbackQuery):
    async with async_session() as session:
        res_rows = await session.execute(select(Row).options(selectinload(Row.seats)))
        rows = res_rows.scalars().all()
    
    header = "📊 <b>KONSERT STATISTIKASI</b>\n"
    header += "⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯\n\n"
    
    total_seats = 0
    total_booked = 0
    rows_text = ""
    
    for row in rows:
        booked = len([s for s in row.seats if s.is_booked])
        free = row.total_seats - booked
        total_seats += row.total_seats
        total_booked += booked
        
        # Progress bar yaratish (10 ta blokli)
        percent = (booked / row.total_seats) * 100 if row.total_seats > 0 else 0
        filled_blocks = int(percent / 10)
        bar = "🟢" * filled_blocks + "⚪" * (10 - filled_blocks)
        
        rows_text += (
            f"<b>{row.number}-qator</b> | {row.price:,.0f} so'm\n"
            f"{bar} {percent:.0f}%\n"
            f"└ 🎟 Sotildi: <b>{booked}</b> | 🪑 Bo'sh: <b>{free}</b>\n\n"
        )
    
    footer = "⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯\n"
    footer += f"📈 <b>Umumiy sotuv:</b> {total_booked}/{total_seats}\n"
    if total_seats > 0:
        total_percent = (total_booked / total_seats) * 100
        footer += f"📊 <b>Umumiy to'liqlik:</b> {total_percent:.1f}%\n"
    
    final_text = header + rows_text + footer
    
    await callback.message.answer(final_text, reply_markup=get_back_kb("admin_main"), parse_mode="HTML")
    await callback.message.delete()

# --- QR Scanner ---
@router.callback_query(F.data == "admin_qr_scanner")
async def process_qr_scanner(callback: CallbackQuery):
    # This should be a link to the Web App
    # For now, a placeholder
    await callback.message.answer(
        "🔍 QR Scanner bo'limi (Web App):\n\nBu bo'limda foydalanuvchi chiptasini skaner qilishingiz mumkin.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📷 Skanerlashni boshlash", web_app=types.WebAppInfo(url="https://yourdomain.com/scan"))],
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin_main")]
        ])
    )
    await callback.message.delete()

# Skipping Sell and Stats for now to keep file size manageable, will add in next step.
