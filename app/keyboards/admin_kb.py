from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.types import ReplyKeyboardMarkup, InlineKeyboardMarkup
from app.database.models import ProductStatus

def get_admin_main_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="Додати товар")
    builder.button(text="Список товарів")
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def get_cancel_kb() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    builder.button(text="Скасувати")
    return builder.as_markup(resize_keyboard=True)

def get_product_manage_kb(product_id: int, status: ProductStatus) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if status == ProductStatus.AVAILABLE:
        builder.button(text="❌ Позначити як продано", callback_data=f"sold_{product_id}")
    builder.button(text="🗑 Видалити", callback_data=f"delete_{product_id}")
    builder.adjust(1)
    return builder.as_markup()
