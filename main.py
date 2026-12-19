import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 1859707769  # Sizning ID

bot = Bot(token=TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# --- Holatlar (Navbat olish jarayoni) ---
class NavbatState(StatesGroup):
    ism = State()
    telefon = State()
    model = State()
    muammo = State()
    vaqt = State()

# --- Asosiy menyu ---
def main_menu():
    kb = ReplyKeyboardBuilder()
    kb.button(text="📱 Xizmatlar va Narxlar")
    kb.button(text="📅 Navbat olish")
    kb.button(text="📍 Manzil va Ish vaqti")
    kb.button(text="📞 Bog‘lanish")
    kb.adjust(2)
    return kb.as_markup(resize_keyboard=True)

# --- /start ---
@dp.message(CommandStart())
async def start(message: types.Message):
    await message.answer(
        "Assalomu alaykum!\n\nTelefon ustaxonamizning rasmiy botiga xush kelibsiz.\nQanday yordam bera olaman?",
        reply_markup=main_menu()
    )

# --- Xizmatlar ---
@dp.message(F.text == "📱 Xizmatlar va Narxlar")
async def services(message: types.Message):
    text = (
        "📱 <b>Xizmatlar va taxminiy narxlar:</b>\n\n"
        "• Ekran almashtirish — 180.000 so‘mdan\n"
        "• Batareya almashtirish — 70.000 so‘mdan\n"
        "• Kamera ta’mirlash — 50.000 so‘mdan\n"
        "• Quvvat porti — 30.000 so‘mdan\n"
        "• O‘chib qolgan telefon — Diagnostika bepul\n"
        "• Soft (dasturiy) muammolar — 10.000 so‘mdan\n\n"
        "<i>Aniq narx diagnostikadan keyin aytiladi.</i>"
    )
    await message.answer(text, parse_mode="HTML")

# --- Manzil ---
@dp.message(F.text == "📍 Manzil va Ish vaqti")
async def location(message: types.Message):
    text = (
        "📍 <b>Manzil:</b> Toshkent, Chilonzor tumani, ...\n\n"  # O'zingiznikiga o'zgartiring
        "🕒 <b>Ish vaqti:</b>\n"
        "Dushanba – Shanba: 09:00 – 20:00\n"
        "Yakshanba: 10:00 – 18:00\n\n"
        "🗺️ Lokatsiya Almashiriq MBLshop."
    )
    await message.answer(text, parse_mode="HTML")

# --- Bog'lanish ---
@dp.message(F.text == "📞 Bog‘lanish")
async def contact(message: types.Message):
    await message.answer("📞 Telefon: +998 91 699 57 79\n💬 Yoki shu bot orqali yozishingiz mumkin.")

# --- Navbat olishni boshlash ---
@dp.message(F.text == "📅 Navbat olish")
async def start_navbat(message: types.Message, state: FSMContext):
    await message.answer("Navbat olish uchun ismingizni yozing:", reply_markup=types.ReplyKeyboardRemove())
    await state.set_state(NavbatState.ism)

@dp.message(NavbatState.ism)
async def get_ism(message: types.Message, state: FSMContext):
    await state.update_data(ism=message.text)
    await message.answer("Telefon raqamingizni yozing (masalan: +998901234567):")
    await state.set_state(NavbatState.telefon)

@dp.message(NavbatState.telefon)
async def get_telefon(message: types.Message, state: FSMContext):
    await state.update_data(telefon=message.text)
    await message.answer("Telefon modelingizni yozing (masalan: iPhone 13, Samsung A54):")
    await state.set_state(NavbatState.model)

@dp.message(NavbatState.model)
async def get_model(message: types.Message, state: FSMContext):
    await state.update_data(model=message.text)
    await message.answer("Muammoni qisqacha yozing (ekran sindi, o‘chib qoldi, batareya ushlamaydi...):")
    await state.set_state(NavbatState.muammo)

@dp.message(NavbatState.muammo)
async def get_muammo(message: types.Message, state: FSMContext):
    await state.update_data(muammo=message.text)
    await message.answer("Qaysi kunga va soatga kela olasiz?\nMasalan: Ertaga soat 14:00 yoki 25-dekabr 11:00")
    await state.set_state(NavbatState.vaqt)

@dp.message(NavbatState.vaqt)
async def get_vaqt(message: types.Message, state: FSMContext):
    await state.update_data(vaqt=message.text)
    data = await state.get_data()

    # Mijozga tasdiqlash
    text = (
        "✅ <b>Navbat so‘rovi qabul qilindi!</b>\n\n"
        f"👤 Ism: {data['ism']}\n"
        f"📞 Telefon: {data['telefon']}\n"
        f"📱 Model: {data['model']}\n"
        f"🔧 Muammo: {data['muammo']}\n"
        f"📅 Vaqt: {data['vaqt']}\n\n"
        "Tez orada usta siz bilan bog‘lanadi."
    )
    await message.answer(text, parse_mode="HTML", reply_markup=main_menu())

    # Ustaga xabar
    admin_text = (
        "🆕 <b>Yangi navbat so‘rovi!</b>\n\n"
        f"👤 Ism: {data['ism']}\n"
        f"📞 Telefon: {data['telefon']}\n"
        f"📱 Model: {data['model']}\n"
        f"🔧 Muammo: {data['muammo']}\n"
        f"📅 Vaqt: {data['vaqt']}\n"
        f"🆔 Mijoz ID: {message.from_user.id}"
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"confirm_{message.from_user.id}"),
            InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"reject_{message.from_user.id}")
        ]
    ])

    await bot.send_message(ADMIN_ID, admin_text, parse_mode="HTML", reply_markup=keyboard)
    await state.clear()

# --- Admin tugmalari ---
@dp.callback_query(F.data.startswith("confirm_"))
async def confirm_navbat(callback: types.CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    await callback.message.edit_text(callback.message.text + "\n\n✅ <b>Tasdiqlandi</b>", parse_mode="HTML")
    await bot.send_message(user_id, "✅ Sizning navbatingiz <b>tasdiqlandi</b>!\nKutib qolamiz.", parse_mode="HTML")
    await callback.answer("Tasdiqlandi")

@dp.callback_query(F.data.startswith("reject_"))
async def reject_navbat(callback: types.CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    await callback.message.edit_text(callback.message.text + "\n\n❌ <b>Bekor qilindi</b>", parse_mode="HTML")
    await bot.send_message(user_id, "❌ Afsuski, tanlagan vaqtingiz band.\nBoshqa vaqtga navbat oling.", parse_mode="HTML")
    await callback.answer("Bekor qilindi")

# --- Ishga tushirish ---
async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
