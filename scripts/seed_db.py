import asyncio
import decimal
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from domain.models import Order
from domain.enums import OrderStatus
from core.config import settings

async def seed():
    engine = create_async_engine(settings.DATABASE_URL)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        # Проверяем есть ли уже заказы
        from sqlalchemy import select
        result = await session.execute(select(Order))
        if result.scalars().first():
            print("Database already has orders. Skipping seeding.")
            return

        orders = [
            Order(amount=decimal.Decimal("1000.00"), status=OrderStatus.not_paid),
            Order(amount=decimal.Decimal("5500.50"), status=OrderStatus.not_paid),
            Order(amount=decimal.Decimal("100.00"), status=OrderStatus.not_paid),
            Order(amount=decimal.Decimal("12345.67"), status=OrderStatus.not_paid),
        ]
        
        session.add_all(orders)
        await session.commit()
        print(f"Successfully seeded {len(orders)} orders.")

if __name__ == "__main__":
    asyncio.run(seed())
