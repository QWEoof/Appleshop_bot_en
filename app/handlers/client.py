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

@client_router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Hi! Welcome to <b>APPLE SHOP</b> 🍏\n\n"
        "Here you will find the latest iPhones at the best prices.\n"
        "Use the menu below to navigate 👇",
        reply_markup=get_main_menu_kb()
    )

@client_router.message(F.text == "📱 Catalog")
@client_router.callback_query(F.data == "back_categories")
async def show_categories(event: Message | CallbackQuery):
    text = "Choose the model you are interested in:"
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
            await callback.answer("There are currently no products in this category. You can subscribe to updates!", show_alert=True)
            return await callback.message.answer(
                f"Would you like to receive notifications when {category} becomes available?",
                reply_markup=get_sub_kb(category)
            )
        
        await show_product_page(callback, products, 0, category)

async def show_product_page(callback: CallbackQuery, products, page: int, category: str):
    product = products[page]
    total_pages = len(products)
    
    # Select category emoji
    cat_emoji = "📱"
    if product.category == "Macbook":
        cat_emoji = "💻"
    elif product.category == "Other":
        cat_emoji = "📦"

    caption = (
        f"{cat_emoji} <b>{product.model}</b>\n\n"
        f"💰 Price: {product.price} UAH\n"
        f'<tg-emoji emoji-id="5454125707300978880">🔋</tg-emoji> Battery: {product.battery_health}%\n'
        f"📝 Description: {product.description}\n\n"
        f"✨ Status: {product.status.value}"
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
        "To place an order, please send your phone number using the button below 👇",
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
            return await message.answer("Please send a valid phone number.")
    
    data = await state.get_data()
    product_id = data['product_id']
    
    async with SessionLocal() as session:
        product = await get_product_by_id(session, product_id)
        if product and product.status == ProductStatus.AVAILABLE:
            await update_product_status(session, product_id, ProductStatus.RESERVED)
            
            user = message.from_user
            admin_text = (
                f"🔥 <b>NEW ORDER!</b>\n\n"
                f"👤 Client: @{user.username or 'no username'}\n"
                f"📞 Tel: {phone}\n"
                f"📦 Product: {product.model}\n"
                f"💰 Price: {product.price} UAH\n"
                f"🕒 Status: RESERVED"
            )
            await bot.send_message(config.ADMIN_ID, admin_text)
            
            await message.answer(
                f'<tg-emoji emoji-id="5206607081334906820">✅</tg-emoji> Thank you! Your request has been received. A manager will contact you shortly.\n'
                "The product has been reserved for you.",
                reply_markup=get_main_menu_kb()
            )
        else:
            await message.answer("Unfortunately, this product is already sold or reserved.", reply_markup=get_main_menu_kb())
    
    await state.clear()

@client_router.callback_query(F.data.startswith("sub_"))
async def process_sub(callback: CallbackQuery):
    model = callback.data.split("_")[1]
    async with SessionLocal() as session:
        await add_subscription(session, callback.from_user.id, model)
        await callback.answer(f"You have subscribed to notifications for {model}!", show_alert=True)
        await callback.message.delete()

@client_router.message(F.text == "📞 Contact Manager")
async def contact_manager(message: Message):
    await message.answer(
        "For consultation and ordering, message the manager: @username123\n"
        "Or call: +1234567890"
    )
