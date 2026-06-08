# 🍏 APPLE SHOP BOT

Telegram bot for selling iPhones with automatic synchronization to a channel.

## 🚀 Quick Start (Docker)

1. Install Docker and Docker Compose.
2. Create a `.env` file based on the example:
   ```env
   BOT_TOKEN=your_token
   ADMIN_ID=your_telegram_id
   CHANNEL_ID=your_channel_id
   ```
3. Start the project:
   ```bash
   docker-compose up -d --build
   ```

## 🛠 Administration

- Send `/admin` to the bot (if your ID is listed in ADMIN_ID).
- **Add Product**: Step-by-step constructor. Once finished, the product will automatically appear in the channel.
- **Product List**: Ability to mark a product as "Sold" (automatically crosses out the post in the channel) or delete it.

## 📱 Client Features

- **Catalog**: Filtering by models and pagination.
- **Notifications**: Ability to subscribe to models that are currently out of stock.

## 🛡 Security and Stability

- Uses PostgreSQL for reliable data storage.
- Asynchronous architecture based on aiogram 3.x.
- Automatic restart via Docker in case of failures.

---
Developed specifically for APPLE SHOP.
