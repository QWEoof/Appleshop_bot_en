import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from app.config import config
from app.database.engine import engine, Base
from app.handlers.client import client_router
from app.handlers.admin import admin_router

async def main():
    logging.basicConfig(level=logging.INFO)
    
    import os
    if not os.path.exists('data'):
        os.makedirs('data')
    
    # Create tables (for development, better use migrations in production)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    bot = Bot(
        token=config.BOT_TOKEN.get_secret_value(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()

    dp.include_router(admin_router)
    dp.include_router(client_router)

    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
