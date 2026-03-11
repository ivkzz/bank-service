from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from services.payment_service import PaymentService


def get_payment_service(session: AsyncSession = Depends(get_db)) -> PaymentService:
    """Провайдер зависимости (Dependency) для получения экземпляра PaymentService."""
    return PaymentService(session)
