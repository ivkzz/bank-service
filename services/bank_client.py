"""Модуль интеграции с внешним банковским API для проведения эквайринговых операций."""

import logging
from decimal import Decimal
from typing import Optional

import httpx
from pydantic import BaseModel

from core.config import settings

logger = logging.getLogger(__name__)


class AcquiringStartRequest(BaseModel):
    """Схема запроса для инициализации платежа в банковском API."""

    order_id: str
    amount: Decimal


class AcquiringStartResponse(BaseModel):
    """Схема ответа от банковского API при инициации платежа."""

    success: bool
    payment_id: Optional[str] = None
    error: Optional[str] = None


class AcquiringCheckResponse(BaseModel):
    """Схема ответа от банковского API при проверке статуса платежа."""

    payment_id: Optional[str] = None
    amount: Optional[Decimal] = None
    status: Optional[str] = None
    paid_at: Optional[str] = None
    error: Optional[str] = None


class BankAPIClient:
    """Клиент для взаимодействия с API банковского эквайринга."""

    def __init__(self):
        self.base_url = settings.BANK_API_URL

    async def acquiring_start(
        self, order_id: str, amount: Decimal
    ) -> AcquiringStartResponse:
        """Инициирует платежную сессию на стороне банка."""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/acquiring_start",
                    json={"order_id": order_id, "amount": str(amount)},
                    timeout=5.0,
                )
                response.raise_for_status()
                data = response.json()
                if "error" in data:
                    return AcquiringStartResponse(success=False, error=data["error"])
                return AcquiringStartResponse(
                    success=True, payment_id=data["payment_id"]
                )
            except httpx.RequestError as e:
                logger.error("Error calling acquiring_start: %s", e)
                return AcquiringStartResponse(success=False, error=str(e))

    async def acquiring_check(self, payment_id: str) -> AcquiringCheckResponse:
        """Запрашивает актуальный статус платежа у банка по идентификатору."""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/acquiring_check",
                    json={"payment_id": payment_id},
                    timeout=5.0,
                )
                response.raise_for_status()
                data = response.json()
                if "error" in data:
                    return AcquiringCheckResponse(error=data["error"])
                return AcquiringCheckResponse(**data)
            except httpx.RequestError as e:
                logger.error("Error calling acquiring_check: %s", e)
                return AcquiringCheckResponse(error=str(e))
