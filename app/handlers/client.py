from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InputMediaPhoto
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

from app.database.engine import SessionLocal
from app.database.requests import get_products_by_category, get_product_by_id, update_product_status, add_subscription
from app.keyboards.client_kb import get_main_menu_kb, get_categories_kb, get_product_card_kb, get_phone_kb, get_sub_kb
from app.database.models import ProductStatus
from app.config import config

client_router = Router()

class OrderProcess(StatesGroup):
    phone = State()

class TradeInProcess(StatesGroup):
    model = State()
    memory = State()
    battery = State()
    condition = State()

@client_router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Привіт! Ласкаво просимо до <b>APPLE SHOP</b> 🍏\n\n"
        "Тут ти знайдеш актуальні iPhone за найкращими цінами.\n"
        "Використовуй меню нижче для навігації 👇",
        reply_markup=get_main_menu_kb()
    )

@client_router.message(F.text == "📱 Каталог")
@client_router.callback_query(F.data == "back_categories")
async def show_categories(event: Message | CallbackQuery):
    text = "Виберіть модель, яка вас цікавить:"
    if isinstance(event, Message):
        await event.answer(text, reply_markup=get_categories_kb())
    else:
        # If it's a callback, we check if the message has a photo
        if event.message.photo:
            await event.message.answer(text, reply_markup=get_categories_kb())
            await event.message.delete()
        else:
            await event.message.edit_text(text, reply_markup=get_categories_kb())

@client_router.callback_query(F.data.startswith("cat_"))
async def show_category_products(callback: CallbackQuery):
    category = callback.data.split("_")[1]
    async with SessionLocal() as session:
        products = await get_products_by_category(session, category)
        
        if not products:
            await callback.answer("Наразі немає товарів у цій категорії. Ви можете підписатися на оновлення!", show_alert=True)
            return await callback.message.answer(
                f"Бажаєте отримувати сповіщення, коли з'явиться {category}?",
                reply_markup=get_sub_kb(category)
            )
        
        await show_product_page(callback, products, 0, category)

async def show_product_page(callback: CallbackQuery, products, page: int, category: str):
    product = products[page]
    total_pages = len(products)
    
    caption = (
        f"📱 <b>{product.model}</b>\n\n"
        f"💰 Ціна: {product.price} грн\n"
        f"🔋 АКБ: {product.battery_health}%\n"
        f"📝 Опис: {product.description}\n\n"
        f"✨ Стан: {product.status.value}"
    )
    
    kb = get_product_card_kb(product.id, page, total_pages, category)
    
    try:
        if callback.message.photo:
            await callback.message.edit_media(
                media=InputMediaPhoto(media=product.photo_ids[0], caption=caption),
                reply_markup=kb
            )
        else:
            await callback.message.answer_photo(
                photo=product.photo_ids[0],
                caption=caption,
                reply_markup=kb
            )
            await callback.message.delete()
    except Exception:
        await callback.message.answer_photo(
            photo=product.photo_ids[0],
            caption=caption,
            reply_markup=kb
        )
        await callback.message.delete()

@client_router.callback_query(F.data.startswith("page_"))
async def process_pagination(callback: CallbackQuery):
    _, category, page = callback.data.split("_")
    page = int(page)
    
    async with SessionLocal() as session:
        products = await get_products_by_category(session, category)
        if products:
            await show_product_page(callback, products, page, category)

@client_router.callback_query(F.data.startswith("buy_"))
async def process_buy_start(callback: CallbackQuery, state: FSMContext):
    product_id = int(callback.data.split("_")[1])
    await state.update_data(product_id=product_id)
    await state.set_state(OrderProcess.phone)
    await callback.message.answer(
        "Для оформлення замовлення, будь ласка, надішліть свій номер телефону кнопкою нижче 👇",
        reply_markup=get_phone_kb()
    )
    await callback.answer()

@client_router.message(OrderProcess.phone, F.contact | F.text)
async def process_phone(message: Message, state: FSMContext, bot: Bot):
    if message.contact:
        phone = message.contact.phone_number
    else:
        phone = message.text
        if not (phone.startswith('+') or phone.isdigit()):
            return await message.answer("Будь ласка, надішліть коректний номер телефону.")
    
    data = await state.get_data()
    product_id = data['product_id']
    
    async with SessionLocal() as session:
        product = await get_product_by_id(session, product_id)
        if product and product.status == ProductStatus.AVAILABLE:
            await update_product_status(session, product_id, ProductStatus.RESERVED)
            
            user = message.from_user
            admin_text = (
                f"🔥 <b>НОВЕ ЗАМОВЛЕННЯ!</b>\n\n"
                f"👤 Клієнт: @{user.username or 'без юзернейму'}\n"
                f"📞 Тел: {phone}\n"
                f"📦 Товар: {product.model}\n"
                f"💰 Ціна: {product.price} грн\n"
                f"🕒 Статус: ЗАБРОНЬОВАНО"
            )
            await bot.send_message(config.ADMIN_ID, admin_text)
            
            await message.answer(
                "✅ Дякуємо! Ваша заявка прийнята. Менеджер зв'яжеться з вами найближчим часом.\n"
                "Товар заброньовано за вами.",
                reply_markup=get_main_menu_kb()
            )
        else:
            await message.answer("На жаль, цей товар вже проданий або заброньований.", reply_markup=get_main_menu_kb())
    
    await state.clear()

@client_router.message(F.text == "🔄 Оцінити свій iPhone (Trade-in)")
async def trade_in_start(message: Message, state: FSMContext):
    await state.set_state(TradeInProcess.model)
    await message.answer("Введіть модель вашого iPhone (напр. iPhone 12):", reply_markup=get_phone_kb())

@client_router.message(TradeInProcess.model)
async def ti_model(message: Message, state: FSMContext):
    if message.text == "Скасувати":
        await state.clear()
        return await message.answer("Скасовано", reply_markup=get_main_menu_kb())
    await state.update_data(model=message.text)
    await state.set_state(TradeInProcess.memory)
    await message.answer("Об'єм пам'яті (ГБ):")

@client_router.message(TradeInProcess.memory)
async def ti_memory(message: Message, state: FSMContext):
    await state.update_data(memory=message.text)
    await state.set_state(TradeInProcess.battery)
    await message.answer("Стан АКБ (%):")

@client_router.message(TradeInProcess.battery)
async def ti_battery(message: Message, state: FSMContext):
    await state.update_data(battery=message.text)
    await state.set_state(TradeInProcess.condition)
    await message.answer("Чи був у ремонті? Опишіть стан одним повідомленням:")

@client_router.message(TradeInProcess.condition)
async def ti_finish(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    user = message.from_user
    
    admin_text = (
        f"🔄 <b>ЗАЯВКА НА TRADE-IN</b>\n\n"
        f"👤 Клієнт: @{user.username or 'без юзернейму'}\n"
        f"📱 Модель: {data['model']} {data['memory']}GB\n"
        f"🔋 АКБ: {data['battery']}%\n"
        f"📝 Стан: {message.text}"
    )
    await bot.send_message(config.ADMIN_ID, admin_text)
    
    await message.answer(
        "Дякуємо! Ваша заявка на Trade-in надіслана. Менеджер проведе попередню оцінку та напише вам.",
        reply_markup=get_main_menu_kb()
    )
    await state.clear()

@client_router.callback_query(F.data.startswith("sub_"))
async def process_sub(callback: CallbackQuery):
    model = callback.data.split("_")[1]
    async with SessionLocal() as session:
        await add_subscription(session, callback.from_user.id, model)
        await callback.answer(f"Ви підписалися на сповіщення про {model}!", show_alert=True)
        await callback.message.delete()

@client_router.message(F.text == "📞 Зв'язок з менеджером")
async def contact_manager(message: Message):
    await message.answer("Для консультації та замовлення пишіть менеджеру: @your_manager_handle")
