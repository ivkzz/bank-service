from typing import List, Optional
import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from domain.models import Order, Payment

class OrderRepository:
    def __init__(self, session: AsyncSession):
        self.session = session
        
    async def create(self, order: Order) -> Order:
        self.session.add(order)
        await self.session.flush()
        return order
        
    async def get_by_id(self, order_id: uuid.UUID, lock_for_update: bool = False) -> Optional[Order]:
        stmt = select(Order).where(Order.id == order_id)
        if lock_for_update:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def list_all(self) -> List[Order]:
        stmt = select(Order).order_by(Order.created_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

class PaymentRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, payment: Payment) -> Payment:
        self.session.add(payment)
        await self.session.flush()
        return payment

    async def get_by_id(self, payment_id: uuid.UUID, lock_for_update: bool = False) -> Optional[Payment]:
        stmt = select(Payment).where(Payment.id == payment_id)
        if lock_for_update:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_by_external_id(self, external_id: str, lock_for_update: bool = False) -> Optional[Payment]:
        stmt = select(Payment).where(Payment.external_id == external_id)
        if lock_for_update:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_by_order_id(self, order_id: uuid.UUID) -> List[Payment]:
        stmt = select(Payment).where(Payment.order_id == order_id)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
