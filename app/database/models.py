from sqlalchemy import BigInteger, String, Integer, Enum, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.database.engine import Base
import enum

class ProductStatus(enum.Enum):
    AVAILABLE = "в наявності"
    RESERVED = "бронь"
    SOLD = "продано"

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[str | None] = mapped_column(String(255))
    is_admin: Mapped[bool] = mapped_column(default=False)

class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model: Mapped[str] = mapped_column(String(255))
    price: Mapped[int] = mapped_column(Integer)
    battery_health: Mapped[int] = mapped_column(Integer)
    status: Mapped[ProductStatus] = mapped_column(Enum(ProductStatus), default=ProductStatus.AVAILABLE)
    description: Mapped[str] = mapped_column(String(1000))
    photo_ids: Mapped[list[str]] = mapped_column(JSON)
    channel_message_id: Mapped[int | None] = mapped_column(Integer)

class NotificationSubscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    model_pattern: Mapped[str] = mapped_column(String(255)) # e.g. "iPhone 14"
