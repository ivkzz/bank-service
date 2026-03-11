import httpx
from pydantic import BaseModel
from typing import Optional
from decimal import Decimal
from core.config import settings
import logging

logger = logging.getLogger(__name__)

class AcquiringStartRequest(BaseModel):
    order_id: str
    amount: Decimal

class AcquiringStartResponse(BaseModel):
    success: bool
    payment_id: Optional[str] = None
    error: Optional[str] = None

class AcquiringCheckResponse(BaseModel):
    payment_id: Optional[str] = None
    amount: Optional[Decimal] = None
    status: Optional[str] = None
    paid_at: Optional[str] = None
    error: Optional[str] = None

class BankAPIClient:
    def __init__(self):
        self.base_url = settings.BANK_API_URL

    async def acquiring_start(self, order_id: str, amount: Decimal) -> AcquiringStartResponse:
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/acquiring_start",
                    json={"order_id": order_id, "amount": str(amount)},
                    timeout=5.0
                )
                response.raise_for_status()
                data = response.json()
                if "error" in data:
                    return AcquiringStartResponse(success=False, error=data["error"])
                return AcquiringStartResponse(success=True, payment_id=data["payment_id"])
            except Exception as e:
                logger.error("Error calling acquiring_start: %s", e)
                return AcquiringStartResponse(success=False, error=str(e))

    async def acquiring_check(self, payment_id: str) -> AcquiringCheckResponse:
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/acquiring_check",
                    json={"payment_id": payment_id},
                    timeout=5.0
                )
                response.raise_for_status()
                data = response.json()
                if "error" in data:
                    return AcquiringCheckResponse(error=data["error"])
                return AcquiringCheckResponse(**data)
            except Exception as e:
                logger.error("Error calling acquiring_check: %s", e)
                return AcquiringCheckResponse(error=str(e))
