import logging
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

from app.config import config
from app.database.engine import SessionLocal
from app.database.requests import (
    add_product, 
    get_all_products, 
    update_product_status, 
    get_product_by_id, 
    get_subscriptions_for_model,
    delete_product
)
from app.database.models import ProductStatus
from app.keyboards.admin_kb import get_admin_main_kb, get_cancel_kb, get_product_manage_kb, get_admin_category_kb

admin_router = Router()

class AddProduct(StatesGroup):
    category = State()
    model = State()
    price = State()
    battery_health = State()
    description = State()
    photos = State()

@admin_router.message(F.from_user.id == config.ADMIN_ID, Command("admin"))
@admin_router.message(F.from_user.id == config.ADMIN_ID, F.text == "Cancel")
async def admin_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Control Panel:", reply_markup=get_admin_main_kb())

@admin_router.message(F.from_user.id == config.ADMIN_ID, F.text == "Add product")
async def start_add_product(message: Message, state: FSMContext):
    await state.set_state(AddProduct.category)
    await message.answer("Select product category:", reply_markup=get_admin_category_kb())

@admin_router.message(AddProduct.category)
async def process_category(message: Message, state: FSMContext):
    if message.text not in ["iPhone", "Macbook", "Other"]:
        return await message.answer("Please select a category from the buttons.")
    await state.update_data(category=message.text)
    await state.set_state(AddProduct.model)
    await message.answer(f"Enter {message.text} model:", reply_markup=get_cancel_kb())

@admin_router.message(AddProduct.model)
async def process_model(message: Message, state: FSMContext):
    await state.update_data(model=message.text)
    await state.set_state(AddProduct.price)
    await message.answer("Enter price in UAH:")

@admin_router.message(AddProduct.price)
async def process_price(message: Message, state: FSMContext):
    if message.text == "Cancel":
        await state.clear()
        return await message.answer("Cancelled", reply_markup=get_admin_main_kb())
    if not message.text.isdigit():
        return await message.answer("Please enter a number (price in UAH).")
    await state.update_data(price=int(message.text))
    await state.set_state(AddProduct.battery_health)
    await message.answer("Enter Battery Health (%):")

@admin_router.message(AddProduct.battery_health)
async def process_battery(message: Message, state: FSMContext):
    if message.text == "Cancel":
        await state.clear()
        return await message.answer("Cancelled", reply_markup=get_admin_main_kb())
    if not message.text.isdigit() or not (0 < int(message.text) <= 100):
        return await message.answer("Please enter a number from 1 to 100.")
    await state.update_data(battery_health=int(message.text))
    await state.set_state(AddProduct.description)
    await message.answer("Enter description (details, condition):")

@admin_router.message(AddProduct.description)
async def process_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(AddProduct.photos)
    await message.answer("Send product photos (you can send multiple, one by one or as an album):")

@admin_router.message(AddProduct.photos, F.photo)
async def process_photos(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    photo_ids = data.get('photo_ids', [])
    photo_ids.append(message.photo[-1].file_id)
    await state.update_data(photo_ids=photo_ids)
    
    await message.answer(f"Photo received ({len(photo_ids)}). If that's all, press /done", reply_markup=get_cancel_kb())

@admin_router.message(AddProduct.photos, Command("done"))
async def finish_add_product(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    if not data.get('photo_ids'):
        return await message.answer("Please send at least one photo.")
    
    logging.info(f"Attempting to post to channel ID: {config.CHANNEL_ID}")
    
    # Select category emoji
    cat_emoji = "📱"
    if data['category'] == "Macbook":
        cat_emoji = "💻"
    elif data['category'] == "Other":
        cat_emoji = "📦"

    # Prepare text
    caption = (
        f"{cat_emoji} <b>{data['model']}</b>\n\n"
        f"💰 Price: {data['price']} UAH\n"
        f'<tg-emoji emoji-id="5454125707300978880">🔋</tg-emoji> Battery: {data["battery_health"]}%\n'
        f"📝 Description: {data['description']}\n\n"
        f'<tg-emoji emoji-id="5206607081334906820">✅</tg-emoji> Status: In stock\n\n'
        f"🤝 <b>Order contacts:</b>\n"
        f"👤 Manager: @username123\n"
        f"📞 Tel: +1234567890"
    )
    
    # Sending to channel
    try:
        channel_msg = await bot.send_photo(
            chat_id=config.CHANNEL_ID,
            photo=data['photo_ids'][0],
            caption=caption
        )
    except Exception as e:
        logging.error(f"Failed to post to channel: {e}")
        return await message.answer(f'<tg-emoji emoji-id="5314430517314075350">❌</tg-emoji> <b>Error posting to channel!</b>\n\nCheck if the bot is a channel administrator.\nError: {e}')
    
    data['channel_message_id'] = channel_msg.message_id
    
    async with SessionLocal() as session:
        product = await add_product(session, data)
        
        # Notify subscribers
        subs = await get_subscriptions_for_model(session, product.model)
        for sub in subs:
            try:
                await bot.send_message(
                    sub.user_id,
                    f"🔔 <b>Great news!</b>\n\nNow in stock: <b>{product.model}</b>\nPrice: {product.price} UAH\n\nCheck the catalog!",
                )
            except Exception:
                pass
        
    await state.clear()
    
    # Construct link to the post
    channel_id_str = str(config.CHANNEL_ID).replace("-100", "")
    post_link = f"https://t.me/c/{channel_id_str}/{channel_msg.message_id}"
    
    await message.answer(
        f'<tg-emoji emoji-id="5206607081334906820">✅</tg-emoji> <b>Product added!</b>\n\n🔗 <a href="{post_link}">View in channel</a>', 
        reply_markup=get_admin_main_kb()
    )

@admin_router.message(F.from_user.id == config.ADMIN_ID, F.text == "Product list")
async def list_products(message: Message):
    async with SessionLocal() as session:
        products = await get_all_products(session)
        if not products:
            return await message.answer("No products yet.")
        
        for p in products:
            await message.answer(
                f"ID: {p.id} | {p.model} | {p.price} UAH | Status: {p.status.value}",
                reply_markup=get_product_manage_kb(p.id, p.status)
            )

@admin_router.callback_query(F.data.startswith("sold_"))
async def mark_as_sold(callback: CallbackQuery, bot: Bot):
    product_id = int(callback.data.split("_")[1])
    async with SessionLocal() as session:
        product = await get_product_by_id(session, product_id)
        if product and product.status == ProductStatus.AVAILABLE:
            await update_product_status(session, product_id, ProductStatus.SOLD)
            
            # Select category emoji
            cat_emoji = "📱"
            if product.category == "Macbook":
                cat_emoji = "💻"
            elif product.category == "Other":
                cat_emoji = "📦"

            # Edit channel post
            new_caption = (
                f"<s>{cat_emoji} <b>{product.model}</b>\n\n"
                f"💰 Price: {product.price} UAH\n"
                f'<tg-emoji emoji-id="5454125707300978880">🔋</tg-emoji> Battery: {product.battery_health}%\n'
                f"📝 Description: {product.description}</s>\n\n"
                f'<tg-emoji emoji-id="5314430517314075350">❌</tg-emoji> <b>SOLD</b>'
            )
            
            try:
                await bot.edit_message_caption(
                    chat_id=config.CHANNEL_ID,
                    message_id=product.channel_message_id,
                    caption=new_caption
                )
            except Exception as e:
                logging.error(f"Error editing channel message: {e}")

            await callback.answer("Product marked as sold")
            await callback.message.edit_text(
                f"ID: {product.id} | {product.model} | {product.price} UAH | Status: sold",
                reply_markup=get_product_manage_kb(product.id, ProductStatus.SOLD)
            )

@admin_router.callback_query(F.data.startswith("delete_"))
async def delete_prod(callback: CallbackQuery, bot: Bot):
    product_id = int(callback.data.split("_")[1])
    async with SessionLocal() as session:
        product = await get_product_by_id(session, product_id)
        if product and product.channel_message_id:
            try:
                await bot.delete_message(
                    chat_id=config.CHANNEL_ID,
                    message_id=product.channel_message_id
                )
            except Exception as e:
                logging.error(f"Error deleting channel message: {e}")
        
        await delete_product(session, product_id)
        await callback.answer("Product deleted from database and channel")
        await callback.message.delete()
