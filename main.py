import asyncio
import csv
import html
import io
import logging
import os
import sqlite3
from datetime import datetime

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    FSInputFile,
    BufferedInputFile,
    WebAppInfo,
)
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 1859707769  # Sizning ID
DB_PATH = os.getenv("DB_PATH", "navbat.db")
LOGO_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.png")
GAME_URL = "https://mevalarni-ushla.vercel.app/"

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# ================== USTA MA'LUMOTLARI ==================
# Quyidagi qiymatlarni o‘zingiznikiga almashtiring
USTA_ISM = "Usta ismi"                       # Masalan: Alisher Karimov
USTA_STAJ = "5 yil"                          # Masalan: 5 yil
USTA_TELEFON = "+998 91 699 57 79"
USTA_TELEGRAM_NAME = "@username"             # Ko‘rinadigan nom
USTA_TELEGRAM = "https://t.me/username"      # To‘liq havola
USTA_MUTAXASSISLIK = [
    "iPhone va Samsung ekran almashtirish",
    "Batareya va quvvat porti ta’mirlash",
    "Kamera ta’mirlash",
    "Dasturiy (soft) muammolarni tuzatish",
    "Bepul diagnostika",
]
USTA_IZOH = "Har bir ta’mirlash sifat kafolati bilan bajariladi."

# ================== MA'LUMOTLAR BAZASI ==================
def run(query, params=(), fetch=None):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(query, params)
        conn.commit()
        if fetch == "all":
            return cur.fetchall()
        if fetch == "one":
            return cur.fetchone()
        return cur.lastrowid
    finally:
        conn.close()

def init_db():
    run("""
        CREATE TABLE IF NOT EXISTS navbatlar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            ism TEXT,
            telefon TEXT,
            model TEXT,
            muammo TEXT,
            vaqt TEXT,
            kun_raqami INTEGER,
            holat TEXT DEFAULT 'kutilmoqda',
            yaratilgan TEXT
        )
    """)

STATUS = {
    "kutilmoqda": "⏳ Kutilmoqda",
    "tasdiqlangan": "✅ Tasdiqlangan",
    "bekor": "❌ Bekor qilingan",
}

def esc(text):
    return html.escape(str(text))

# ================== TELEFON NARXLARI ==================
# (model, ekran, batareya, quvvat porti) — narxlar taxminiy, so‘m hisobida
PHONES = {
    "Samsung": [
        ("Galaxy A03", 150000, 60000, 30000),
        ("Galaxy A04", 160000, 60000, 30000),
        ("Galaxy A14", 180000, 70000, 30000),
        ("Galaxy A15", 200000, 70000, 30000),
        ("Galaxy A24", 230000, 80000, 35000),
        ("Galaxy A25", 250000, 85000, 35000),
        ("Galaxy A34", 280000, 90000, 40000),
        ("Galaxy A35", 300000, 90000, 40000),
        ("Galaxy A54", 350000, 100000, 40000),
        ("Galaxy A55", 380000, 100000, 40000),
        ("Galaxy S20 FE", 400000, 110000, 45000),
        ("Galaxy S21", 450000, 110000, 45000),
        ("Galaxy S22", 550000, 120000, 50000),
        ("Galaxy S23", 700000, 130000, 50000),
        ("Galaxy S24", 850000, 140000, 55000),
    ],
    "Redmi": [
        ("Redmi 9A", 120000, 55000, 25000),
        ("Redmi 9C", 130000, 55000, 25000),
        ("Redmi 10A", 130000, 55000, 25000),
        ("Redmi 10C", 140000, 60000, 25000),
        ("Redmi 12C", 150000, 60000, 30000),
        ("Redmi 13C", 160000, 65000, 30000),
        ("Redmi 12", 170000, 70000, 30000),
        ("Redmi 13", 180000, 70000, 30000),
        ("Redmi 14C", 190000, 70000, 30000),
        ("Redmi Note 11", 200000, 75000, 30000),
        ("Redmi Note 12", 230000, 80000, 35000),
        ("Redmi Note 13", 250000, 85000, 35000),
        ("Redmi Note 13 Pro", 300000, 90000, 40000),
        ("Redmi Note 14", 280000, 90000, 35000),
        ("Redmi Note 14 Pro", 380000, 100000, 40000),
    ],
    "Honor": [
        ("Honor X6", 150000, 60000, 30000),
        ("Honor X7", 170000, 65000, 30000),
        ("Honor X8a", 190000, 70000, 30000),
        ("Honor X9a", 220000, 75000, 35000),
        ("Honor X9b", 260000, 85000, 35000),
        ("Honor 90 Lite", 200000, 70000, 30000),
        ("Honor 90", 280000, 90000, 35000),
        ("Honor 200", 300000, 90000, 40000),
        ("Honor 200 Lite", 230000, 80000, 35000),
        ("Honor Magic5 Lite", 320000, 90000, 40000),
        ("Honor Magic6 Lite", 340000, 95000, 40000),
        ("Honor Magic5 Pro", 550000, 120000, 45000),
        ("Honor Magic6 Pro", 600000, 130000, 45000),
        ("Honor Magic7 Lite", 400000, 100000, 40000),
        ("Honor Magic7 Pro", 700000, 140000, 50000),
    ],
    "iPhone": [
        ("iPhone 11", 400000, 120000, 90000),
        ("iPhone 11 Pro", 600000, 120000, 90000),
        ("iPhone 12", 500000, 130000, 90000),
        ("iPhone 12 Pro", 650000, 130000, 90000),
        ("iPhone 13", 550000, 140000, 100000),
        ("iPhone 13 Pro", 750000, 140000, 100000),
        ("iPhone 14", 700000, 150000, 110000),
        ("iPhone 14 Pro", 1200000, 160000, 110000),
        ("iPhone 14 Pro Max", 1400000, 170000, 110000),
        ("iPhone 15", 900000, 160000, 120000),
        ("iPhone 15 Pro", 1300000, 170000, 120000),
        ("iPhone 15 Pro Max", 1500000, 180000, 120000),
        ("iPhone 16", 1000000, 170000, 120000),
        ("iPhone 16 Pro", 1400000, 180000, 130000),
        ("iPhone 16 Pro Max", 1600000, 190000, 130000),
    ],
}
BRANDS = list(PHONES.keys())

def price(p):
    return f"{p:,}".replace(",", " ") + " so‘m"

def home_row(callback_data="home_user"):
    return [InlineKeyboardButton(text="🏠 Bosh menyu", callback_data=callback_data)]

def brands_kb():
    kb = InlineKeyboardBuilder()
    for i, brand in enumerate(BRANDS):
        kb.button(text=brand, callback_data=f"b_{i}")
    kb.adjust(2)
    markup = kb.as_markup()
    markup.inline_keyboard.append(home_row())
    return markup

def models_kb(bi):
    kb = InlineKeyboardBuilder()
    for mi, (name, *_rest) in enumerate(PHONES[BRANDS[bi]]):
        kb.button(text=name, callback_data=f"m_{bi}_{mi}")
    kb.adjust(3)
    markup = kb.as_markup()
    markup.inline_keyboard.append([
        InlineKeyboardButton(text="⬅️ Brendlar", callback_data="brands"),
        InlineKeyboardButton(text="🏠 Bosh menyu", callback_data="home_user"),
    ])
    return markup

# ================== ADMIN KLAVIATURALARI ==================
def admin_menu_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="📋 Barcha navbatlar", callback_data="adm_all")
    kb.button(text="⏳ Kutilayotganlar", callback_data="adm_pending")
    kb.button(text="📊 Statistika", callback_data="adm_stat")
    kb.button(text="📤 Export (CSV)", callback_data="adm_export")
    kb.adjust(1)
    return kb.as_markup()

def admin_back_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🏠 Admin bosh menyu", callback_data="adm_home")
    ]])

def confirm_kb(navbat_id):
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"confirm_{navbat_id}"),
        InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"reject_{navbat_id}"),
    ]])

# ================== ASOSIY MENYU ==================
def main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📝 Navbatga yozilish"), KeyboardButton(text="📋 Mening navbatim")],
            [KeyboardButton(text="❌ Navbatdan chiqish"), KeyboardButton(text="👤 Profil")],
            [KeyboardButton(text="🛠 Xizmatlar va to'lov"), KeyboardButton(text="ℹ️ Ustaxona haqida")],
            [KeyboardButton(text="🎮 Meva o'yini", web_app=WebAppInfo(url=GAME_URL))],
        ],
        resize_keyboard=True,
    )

# ================== FSM ==================
class NavbatState(StatesGroup):
    ism = State()
    telefon = State()
    model = State()
    muammo = State()
    vaqt = State()

# ================== /start ==================
@dp.message(CommandStart())
async def start(message: types.Message):
    await message.answer(
        "Assalomu alaykum!\n\nTelefon ustaxonamizning rasmiy botiga xush kelibsiz.\nQanday yordam bera olaman?",
        reply_markup=main_menu(),
    )

# ================== Xizmatlar ==================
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

# ================== Modellar va narxlar ==================
@dp.message(F.text == "📲 Modellar va narxlar")
async def models_start(message: types.Message):
    await message.answer("Telefon brendini tanlang:", reply_markup=brands_kb())

@dp.callback_query(F.data == "home_user")
async def home_user(callback: types.CallbackQuery):
    await callback.message.answer("🏠 Bosh menyu:", reply_markup=main_menu())
    await callback.answer()

@dp.callback_query(F.data == "brands")
async def back_to_brands(callback: types.CallbackQuery):
    await callback.message.edit_text("Telefon brendini tanlang:", reply_markup=brands_kb())
    await callback.answer()

@dp.callback_query(F.data.startswith("b_"))
async def show_models(callback: types.CallbackQuery):
    bi = int(callback.data.split("_")[1])
    await callback.message.edit_text(
        f"<b>{BRANDS[bi]}</b> modelini tanlang:",
        parse_mode="HTML",
        reply_markup=models_kb(bi),
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("m_"))
async def show_prices(callback: types.CallbackQuery):
    _, bi, mi = callback.data.split("_")
    bi, mi = int(bi), int(mi)
    brand = BRANDS[bi]
    name, screen, battery, port = PHONES[brand][mi]

    text = (
        f"📱 <b>{esc(name)}</b>\n\n"
        f"🖥 Ekran almashtirish: {price(screen)}\n"
        f"🔋 Batareya almashtirish: {price(battery)}\n"
        f"🔌 Quvvat porti: {price(port)}\n\n"
        "<i>Narxlar taxminiy. Aniq narx diagnostikadan keyin aytiladi.</i>"
    )
# ================== O'yin o'ynash ==================
@dp.message(F.text == "🎮 O‘yin o‘ynash")
async def game_section(message: types.Message):
    kb = InlineKeyboardBuilder()
    kb.button(text="▶️ O‘yinni boshlash", web_app=WebAppInfo(url=GAME_URL))
    kb.button(text="🏠 Bosh menyu", callback_data="home_user")
    kb.adjust(1)
    await message.answer(
        "🎮 <b>Mevalarni ushla</b> o‘yini\n\n"
        "Quyidagi tugmani bosib o‘yinni boshlang. "
        "O‘yin Telegram ichida ochiladi.",
        parse_mode="HTML",
        reply_markup=kb.as_markup(),
    )

# ================== Manzil ==================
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

# ================== Bog'lanish (usta haqida + logo) ==================
@dp.message(F.text == "📞 Bog‘lanish")
async def contact(message: types.Message):
    xizmatlar = "\n".join(f"• {esc(x)}" for x in USTA_MUTAXASSISLIK)
    text = (
        "👨‍🔧 <b>Usta haqida:</b>\n\n"
        f"👤 Ism: <b>{esc(USTA_ISM)}</b>\n"
        f"🏅 Ish staji: <b>{esc(USTA_STAJ)}</b>\n\n"
        f"🛠 <b>Xizmatlar:</b>\n{xizmatlar}\n\n"
        f"{esc(USTA_IZOH)}\n\n"
        f"📞 Telefon: {esc(USTA_TELEFON)}\n"
        f"✈️ Telegram: <a href=\"{USTA_TELEGRAM}\">{esc(USTA_TELEGRAM_NAME)}</a>\n\n"
        "💬 Yoki shu bot orqali navbat oling."
    )
    await message.answer_photo(
        FSInputFile(LOGO_PATH),
        caption=text,
        parse_mode="HTML",
    )

# ================== Navbat olish ==================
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

    today_count = run(
        "SELECT COUNT(*) AS n FROM navbatlar WHERE date(yaratilgan) = date('now','localtime')",
        fetch="one",
    )["n"]
    navbat_id = run(
        """INSERT INTO navbatlar
           (user_id, ism, telefon, model, muammo, vaqt, kun_raqami, yaratilgan)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            message.from_user.id, data["ism"], data["telefon"], data["model"],
            data["muammo"], data["vaqt"], today_count + 1,
            datetime.now().strftime("%Y-%m-%d %H:%M"),
        ),
    )

    text = (
        "✅ <b>Navbat so‘rovi qabul qilindi!</b>\n\n"
        f"🔢 Navbat raqami: <b>#{navbat_id}</b>\n"
        f"👤 Ism: {esc(data['ism'])}\n"
        f"📞 Telefon: {esc(data['telefon'])}\n"
        f"📱 Model: {esc(data['model'])}\n"
        f"🔧 Muammo: {esc(data['muammo'])}\n"
        f"📅 Vaqt: {esc(data['vaqt'])}\n\n"
        "Tez orada usta siz bilan bog‘lanadi."
    )
    await message.answer(text, parse_mode="HTML", reply_markup=main_menu())

    admin_text = (
        "🆕 <b>Yangi navbat so‘rovi!</b>\n\n"
        f"🔢 Navbat: #{navbat_id} (bugun: #{today_count + 1})\n"
        f"👤 Ism: {esc(data['ism'])}\n"
        f"📞 Telefon: {esc(data['telefon'])}\n"
        f"📱 Model: {esc(data['model'])}\n"
        f"🔧 Muammo: {esc(data['muammo'])}\n"
        f"📅 Vaqt: {esc(data['vaqt'])}\n"
        f"🆔 Mijoz ID: {message.from_user.id}"
    )
    await bot.send_message(ADMIN_ID, admin_text, parse_mode="HTML", reply_markup=confirm_kb(navbat_id))
    await state.clear()

# ================== ADMIN PANEL ==================
@dp.message(Command("admin"))
async def admin_panel(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("🛠 <b>Admin panel</b>", parse_mode="HTML", reply_markup=admin_menu_kb())

@dp.callback_query(F.data == "adm_home")
async def adm_home(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer()
    await callback.message.answer("🛠 <b>Admin panel</b>", parse_mode="HTML", reply_markup=admin_menu_kb())
    await callback.answer()

def format_row(r):
    return (
        f"<b>#{r['id']}</b> (bugun #{r['kun_raqami']}) | {r['yaratilgan']}\n"
        f"👤 {esc(r['ism'])} | 📞 {esc(r['telefon'])}\n"
        f"📱 {esc(r['model'])} | {STATUS.get(r['holat'], r['holat'])}"
    )

@dp.callback_query(F.data == "adm_all")
async def adm_all(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer()
    rows = run("SELECT * FROM navbatlar ORDER BY id DESC LIMIT 20", fetch="all")
    if not rows:
        text = "Hali navbatlar yo‘q."
    else:
        text = "📋 <b>Oxirgi 20 ta navbat:</b>\n\n" + "\n\n".join(format_row(r) for r in rows)
    await callback.message.answer(text, parse_mode="HTML", reply_markup=admin_back_kb())
    await callback.answer()

@dp.callback_query(F.data == "adm_pending")
async def adm_pending(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer()
    rows = run("SELECT * FROM navbatlar WHERE holat = 'kutilmoqda' ORDER BY id", fetch="all")
    if not rows:
        await callback.message.answer("✅ Kutilayotgan navbat yo‘q.", reply_markup=admin_back_kb())
    for r in rows:
        await callback.message.answer(
            "⏳ <b>Kutilayotgan navbat</b>\n\n" + format_row(r),
            parse_mode="HTML",
            reply_markup=confirm_kb(r["id"]),
        )
    if rows:
        await callback.message.answer("⬆️ Yuqoridagilar kutilayotgan navbatlar.", reply_markup=admin_back_kb())
    await callback.answer()

@dp.callback_query(F.data == "adm_stat")
async def adm_stat(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer()
    total = run("SELECT COUNT(*) AS n FROM navbatlar", fetch="one")["n"]
    today = run("SELECT COUNT(*) AS n FROM navbatlar WHERE date(yaratilgan)=date('now','localtime')", fetch="one")["n"]
    pending = run("SELECT COUNT(*) AS n FROM navbatlar WHERE holat='kutilmoqda'", fetch="one")["n"]
    done = run("SELECT COUNT(*) AS n FROM navbatlar WHERE holat='tasdiqlangan'", fetch="one")["n"]
    cancelled = run("SELECT COUNT(*) AS n FROM navbatlar WHERE holat='bekor'", fetch="one")["n"]
    text = (
        "📊 <b>Statistika</b>\n\n"
        f"Jami navbatlar: {total}\n"
        f"Bugungi navbatlar: {today}\n"
        f"⏳ Kutilmoqda: {pending}\n"
        f"✅ Tasdiqlangan: {done}\n"
        f"❌ Bekor qilingan: {cancelled}"
    )
    await callback.message.answer(text, parse_mode="HTML", reply_markup=admin_back_kb())
    await callback.answer()

@dp.callback_query(F.data == "adm_export")
async def adm_export(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer()
    rows = run("SELECT * FROM navbatlar ORDER BY id", fetch="all")

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["ID", "Bugungi_raqam", "Ism", "Telefon", "Model", "Muammo",
                     "Vaqt", "Holat", "Yaratilgan", "Mijoz_ID"])
    for r in rows:
        writer.writerow([r["id"], r["kun_raqami"], r["ism"], r["telefon"], r["model"],
                         r["muammo"], r["vaqt"], STATUS.get(r["holat"], r["holat"]),
                         r["yaratilgan"], r["user_id"]])

    # utf-8-sig: Excel o‘zbek harflarini to‘g‘ri ochadi
    data = out.getvalue().encode("utf-8-sig")
    filename = f"navbatlar_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    await callback.message.answer_document(
        BufferedInputFile(data, filename=filename),
        caption=f"📤 Navbatlar eksporti: {len(rows)} ta yozuv",
        reply_markup=admin_back_kb(),
    )
    await callback.answer()

# ================== Admin tugmalari: tasdiqlash / bekor ==================
@dp.callback_query(F.data.startswith("confirm_"))
async def confirm_navbat(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer()
    navbat_id = int(callback.data.split("_")[1])
    row = run("SELECT * FROM navbatlar WHERE id = ?", (navbat_id,), fetch="one")
    if not row:
        return await callback.answer("Topilmadi", show_alert=True)

    run("UPDATE navbatlar SET holat = 'tasdiqlangan' WHERE id = ?", (navbat_id,))
    await callback.message.edit_text(
        callback.message.html_text + "\n\n✅ <b>Tasdiqlandi</b>", parse_mode="HTML"
    )
    await bot.send_message(
        row["user_id"],
        f"✅ Sizning navbatingiz <b>#{navbat_id}</b> tasdiqlandi!\nKutib qolamiz.",
        parse_mode="HTML",
    )
    await callback.answer("Tasdiqlandi")

@dp.callback_query(F.data.startswith("reject_"))
async def reject_navbat(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return await callback.answer()
    navbat_id = int(callback.data.split("_")[1])
    row = run("SELECT * FROM navbatlar WHERE id = ?", (navbat_id,), fetch="one")
    if not row:
        return await callback.answer("Topilmadi", show_alert=True)

    run("UPDATE navbatlar SET holat = 'bekor' WHERE id = ?", (navbat_id,))
    await callback.message.edit_text(
        callback.message.html_text + "\n\n❌ <b>Bekor qilindi</b>", parse_mode="HTML"
    )
    await bot.send_message(
        row["user_id"],
        f"❌ Afsuski, <b>#{navbat_id}</b> raqamli navbat bekor qilindi.\nBoshqa vaqtga navbat oling.",
        parse_mode="HTML",
    )
    await callback.answer("Bekor qilindi")

# ================== Ishga tushirish ==================
async def main():
    logging.basicConfig(level=logging.INFO)
    init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
