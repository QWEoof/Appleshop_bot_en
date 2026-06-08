from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.types import ReplyKeyboardMarkup, InlineKeyboardMarkup
from app.database.models import ProductStatus

def get_admin_main_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="Add product")
    builder.button(text="Product list")
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_admin_category_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="iPhone")
    builder.button(text="Macbook")
    builder.button(text="Other")
    builder.button(text="Cancel")
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_cancel_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="Cancel")
    return builder.as_markup(resize_keyboard=True)

def get_product_manage_kb(product_id: int, status: ProductStatus) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if status == ProductStatus.AVAILABLE:
        builder.button(text="❌ Mark as sold", callback_data=f"sold_{product_id}")
    builder.button(text="🗑 Delete", callback_data=f"delete_{product_id}")
    builder.adjust(1)
    return builder.as_markup()
