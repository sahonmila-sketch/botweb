from aiogram import Router, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, WebAppInfo, ReplyKeyboardRemove
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import SUPER_ADMIN_ID, WEB_APP_URL
from database.db import async_session
from database.models import AdminUser, Concert, Ticket, Seat, Row
from sqlalchemy import select, func
import uuid

router = Router()

# --- HOLATLAR (STATES) ---
class AdminStates(StatesGroup):
    waiting_for_admin_id = State()
    waiting_for_concert_name = State()
    waiting_for_concert_date = State()

# --- YORDAMCHI FUNKSIYA ---
async def check_is_admin(user_id: int):
    """Foydalanuvchi Super Admin yoki bazadagi Admin ekanligini tekshiradi"""
    if user_id == SUPER_ADMIN_ID:
        return True
    async with async_session() as session:
        res = await session.execute(select(AdminUser).where(AdminUser.tg_id == user_id))
        return res.scalar_one_or_none() is not None

# --- ADMIN MENU ---
@router.message(Command("admin"))
async def admin_menu(message: Message):
    # --- JOSUSLIK QATORLARI (Muammoni topish uchun) ---
    await message.answer(
        f"🔍 TEKSHIRUV:\n"
        f"Sizning asil ID raqamingiz: {message.from_user.id}\n"
        f"Kod kutayotgan Super Admin ID: {SUPER_ADMIN_ID}"
    )
    
    if not await check_is_admin(message.from_user.id):
        await message.answer("❌ XATO: Tizim sizni admin deb qabul qilmadi!")
        return

    # Hamma adminlar uchun umumiy tugmalar
    buttons = [
        [KeyboardButton(text="💰 Bilet sotish"), KeyboardButton(text="🔍 QR Scanner", web_app=WebAppInfo(url=WEB_APP_URL))],
        [KeyboardButton(text="📊 Statistika")]
    ]
    
    # Faqat Super Admin ko'radigan tugmalar
    if message.from_user.id == SUPER_ADMIN_ID:
        buttons.append([KeyboardButton(text="➕ Admin qo'shish"), KeyboardButton(text="🎫 Konsert qo'shish")])

    kb = ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)
    await message.answer("🛠 Admin paneliga xush kelibsiz!", reply_markup=kb)

# --- SUPER ADMIN: ADMIN QO'SHISH ---
@router.message(F.text == "➕ Admin qo'shish")
async def add_admin_start(message: Message, state: FSMContext):
    if message.from_user.id != SUPER_ADMIN_ID:
        return
    await message.answer("Yangi adminning Telegram ID-sini yuboring (Faqat raqam):")
    await state.set_state(AdminStates.waiting_for_admin_id)

@router.message(AdminStates.waiting_for_admin_id)
async def add_admin_finish(message: Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Xato! Faqat raqamli ID yuboring:")
        return

    new_id = int(message.text)
    async with async_session() as session:
        # Tekshirish: u allaqachon adminmi?
        res = await session.execute(select(AdminUser).where(AdminUser.tg_id == new_id))
        if res.scalar_one_or_none():
            await message.answer("Bu foydalanuvchi allaqachon admin!")
        else:
            new_admin = AdminUser(tg_id=new_id, name=f"Admin_{new_id}")
            session.add(new_admin)
            await session.commit()
            await message.answer(f"✅ Yangi admin (ID: {new_id}) muvaffaqiyatli qo'shildi!")
    
    await state.clear()

# --- SUPER ADMIN: KONSERT QO'SHISH ---
@router.message(F.text == "🎫 Konsert qo'shish")
async def add_concert_start(message: Message, state: FSMContext):
    if message.from_user.id != SUPER_ADMIN_ID:
        return
    await message.answer("Konsert nomini kiriting:")
    await state.set_state(AdminStates.waiting_for_concert_name)

@router.message(AdminStates.waiting_for_concert_name)
async def add_concert_date(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Konsert sanasi va vaqtini kiriting (masalan: 20-May, 19:00):")
    await state.set_state(AdminStates.waiting_for_concert_date)

@router.message(AdminStates.waiting_for_concert_date)
async def add_concert_finish(message: Message, state: FSMContext):
    data = await state.get_data()
    async with async_session() as session:
        new_concert = Concert(name=data['name'], date=message.text)
        session.add(new_concert)
        await session.commit()
        await message.answer(f"✅ Konsert '{data['name']}' muvaffaqiyatli yaratildi!")
    await state.clear()

# --- ADMIN: STATISTIKA ---
@router.message(F.text == "📊 Statistika")
async def show_stats(message: Message):
    if not await check_is_admin(message.from_user.id):
        return

    async with async_session() as session:
        total_tickets = await session.execute(select(func.count(Ticket.id)))
        used_tickets = await session.execute(select(func.count(Ticket.id)).where(Ticket.is_used == True))
        
        total = total_tickets.scalar()
        used = used_tickets.scalar()
        
        text = (
            f"📊 **Umumiy statistika:**\n\n"
            f"🎫 Sotilgan biletlar: {total}\n"
            f"✅ Kirgan mehmonlar: {used}\n"
            f"⏳ Hali kelmaganlar: {total - used}"
        )
        await message.answer(text, parse_mode="Markdown")

# --- ADMIN: BILET SOTISH ---
@router.message(F.text == "💰 Bilet sotish")
async def sell_ticket_start(message: Message):
    if not await check_is_admin(message.from_user.id):
        return
    
    # Bu yerda sizning bilet sotish handleringiz (user.py dagi kabi) ishlaydi
    # Admin bilet sotganda ism-familiya so'raladi va QR kod generatsiya qilinadi
    await message.answer("Bilet sotish bo'limiga o'tdingiz. Iltimos, mijoz ismini kiriting:")
    # Bu yerda davomi sizning mavjud bilet sotish mantiqingizga ulanadi...