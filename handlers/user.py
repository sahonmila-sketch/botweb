from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from database.db import async_session
from database.models import Concert, Row, Seat
from config import ADMIN_PHONE, ADMIN_USERNAME

router = Router()

def get_user_main_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎶 Konsert haqida", callback_data="user_concert_info")],
        [InlineKeyboardButton(text="🎫 Bilet sotib olish", callback_data="user_buy_ticket")],
        [InlineKeyboardButton(text="📞 Admin bilan bog'lanish", callback_data="user_contact")]
    ])

@router.message(Command("start"))
async def user_start(message: Message):
    await message.answer(
        f"Salom {message.from_user.full_name}! Botimizga xush kelibsiz.\nQuyidagi menyudan foydalaning:",
        reply_markup=get_user_main_kb()
    )

@router.callback_query(F.data == "user_main")
async def user_main_menu(callback: CallbackQuery):
    await callback.message.answer("Asosiy menyu:", reply_markup=get_user_main_kb())
    await callback.message.delete()

@router.callback_query(F.data == "user_concert_info")
async def user_concert_info(callback: CallbackQuery):
    async with async_session() as session:
        res = await session.execute(select(Concert))
        concert = res.scalar_one_or_none()

        if not concert:
            await callback.answer("Konsert ma'lumotlari hali kiritilmagan!", show_alert=True)
            return

        text = (
            f"🎤 <b>{concert.name}</b>\n\n"
            f"📅 Sana: {concert.day} {concert.month} {concert.year}\n"
            f"🕒 Vaqt: {concert.time}\n\n"
            "Biletlarni 'Bilet sotib olish' bo'limidan band qilishingiz mumkin."
        )

        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="user_main")]
        ])

        await callback.message.answer_photo(
            photo=concert.photo_id,
            caption=text,
            reply_markup=kb,
            parse_mode="HTML"
        )
        await callback.message.delete()

@router.callback_query(F.data == "user_buy_ticket")
async def user_buy_ticket(callback: CallbackQuery):
    async with async_session() as session:
        res_c = await session.execute(select(Concert))
        concert = res_c.scalar_one_or_none()

        if not concert:
            await callback.answer("Konsert ma'lumotlari hali kiritilmagan!", show_alert=True)
            return

        res_r = await session.execute(select(Row))
        rows = res_r.scalars().all()

        kb = InlineKeyboardMarkup(inline_keyboard=[])
        for row in rows:
            kb.inline_keyboard.append([InlineKeyboardButton(text=f"{row.number}-qator", callback_data=f"user_row_{row.id}")])
        kb.inline_keyboard.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="user_main")])

        await callback.message.answer_photo(
            photo=concert.hall_photo_id,
            caption="Qatorlardan birini tanlang:",
            reply_markup=kb
        )
        await callback.message.delete()

@router.callback_query(F.data.startswith("user_row_"))
async def process_user_row(callback: CallbackQuery):
    row_id = int(callback.data.split("_")[-1])
    async with async_session() as session:
        res = await session.execute(select(Row).where(Row.id == row_id))
        row = res.scalar_one()

    text = f"{row.number}-qator narxi: {row.price:,.0f} so'm\n\nBand qilish uchun admin bilan bog'laning:"

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👨‍💻 Admin", url=f"https://t.me/{ADMIN_USERNAME.replace('@', '')}")],
        [InlineKeyboardButton(text="📞 Telefon raqami", callback_data="user_show_phone")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="user_buy_ticket")]
    ])

    await callback.message.edit_caption(caption=text, reply_markup=kb)

@router.callback_query(F.data == "user_show_phone")
async def show_phone(callback: CallbackQuery):
    await callback.answer(f"Admin tel: {ADMIN_PHONE}", show_alert=True)

@router.callback_query(F.data == "user_contact")
async def user_contact(callback: CallbackQuery):
    text = f"📞 Admin bilan bog'lanish:\n\nTelegram: {ADMIN_USERNAME}\nTelefon: {ADMIN_PHONE}"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="user_main")]
    ])
    await callback.message.answer(text, reply_markup=kb)
    await callback.message.delete()