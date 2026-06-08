from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from app.database.models import Product, ProductStatus, NotificationSubscription

async def add_product(session: AsyncSession, data: dict):
    product = Product(
        category=data.get('category', 'iPhone'),
        model=data['model'],
        price=data['price'],
        battery_health=data['battery_health'],
        description=data['description'],
        photo_ids=data['photo_ids'],
        status=ProductStatus.AVAILABLE,
        channel_message_id=data.get('channel_message_id')
    )
    session.add(product)
    await session.commit()
    await session.refresh(product)
    return product

async def get_all_products(session: AsyncSession):
    result = await session.execute(select(Product))
    return result.scalars().all()

async def get_product_by_id(session: AsyncSession, product_id: int):
    return await session.get(Product, product_id)

async def update_product_status(session: AsyncSession, product_id: int, status: ProductStatus):
    await session.execute(
        update(Product).where(Product.id == product_id).values(status=status)
    )
    await session.commit()

async def delete_product(session: AsyncSession, product_id: int):
    await session.execute(delete(Product).where(Product.id == product_id))
    await session.commit()

async def get_products_by_category(session: AsyncSession, category: str):
    query = select(Product).where(Product.status == ProductStatus.AVAILABLE)
    if category != "all":
        # First try exact match on category field
        # For backward compatibility and specialized subcategories (like "iPhone 14"), 
        # we check both the category field and the model name
        if category in ["iPhone", "Macbook", "Other"]:
            query = query.where(Product.category == category)
        else:
            query = query.where(Product.model.ilike(f"%{category}%"))
    
    result = await session.execute(query)
    return result.scalars().all()

async def add_subscription(session: AsyncSession, user_id: int, model: str):
    sub = NotificationSubscription(user_id=user_id, model_pattern=model)
    session.add(sub)
    await session.commit()

async def get_subscriptions_for_model(session: AsyncSession, model_name: str):
    # Find subs where model_name contains model_pattern (e.g. "iPhone 14 Pro" matches "iPhone 14")
    # Correct way to use ilike in SQLAlchemy: column.ilike(pattern)
    from sqlalchemy import literal
    result = await session.execute(
        select(NotificationSubscription).where(
            literal(model_name).ilike("%" + NotificationSubscription.model_pattern + "%") |
            NotificationSubscription.model_pattern.ilike("%" + model_name + "%")
        )
    )
    return result.scalars().all()
