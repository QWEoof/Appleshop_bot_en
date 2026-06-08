from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.types import ReplyKeyboardMarkup, InlineKeyboardMarkup
from app.database.models import Product

def get_main_menu_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="📱 Catalog")
    builder.button(text="📞 Contact Manager")
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)

def get_categories_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="iPhone", callback_data="cat_iPhone")
    builder.button(text="Macbook", callback_data="cat_Macbook")
    builder.button(text="Other", callback_data="cat_Other")
    builder.button(text="All models", callback_data="cat_all")
    builder.adjust(2)
    return builder.as_markup()

def get_product_card_kb(product_id: int, current_page: int, total_pages: int, category: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    # Buy button
    builder.button(text="💳 Reserve / Buy", callback_data=f"buy_{product_id}")
    
    # Navigation row (only arrows)
    nav_buttons = []
    if current_page > 0:
        builder.button(text="⬅️ Back", callback_data=f"page_{category}_{current_page-1}")
        nav_buttons.append(1)
    
    if current_page < total_pages - 1:
        builder.button(text="Next ➡️", callback_data=f"page_{category}_{current_page+1}")
        nav_buttons.append(1)
    
    builder.button(text="🔙 To Categories", callback_data="back_categories")
    
    # Layout: 1 for buy button, len(nav_buttons) for arrows, 1 for back to categories
    rows = [1]
    if nav_buttons:
        rows.append(len(nav_buttons))
    rows.append(1)
    
    builder.adjust(*rows)
    return builder.as_markup()

def get_phone_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="📱 Send phone number", request_contact=True)
    builder.button(text="Cancel")
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)

def get_sub_kb(model: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🔔 Notify when available", callback_data=f"sub_{model}")
    return builder.as_markup()
