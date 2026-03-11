import datetime
import uuid
from decimal import Decimal
from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/bank.api", tags=["Bank API Mock"])


class AcquiringStartReq(BaseModel):
    """Схема запроса для старта транзакции (мок)."""

    order_id: str
    amount: str


class AcquiringCheckReq(BaseModel):
    """Схема запроса для проверки статуса транзакции (мок)."""

    payment_id: str


# Внутриигровое хранилище для мока банка
mock_db: dict[str, dict[str, Any]] = {}


@router.post("/acquiring_start")
async def bank_acquiring_start(req: AcquiringStartReq):
    """Эмулирует создание платежа на стороне эквайринга."""
    payment_id = str(uuid.uuid4())
    mock_db[payment_id] = {
        "payment_id": payment_id,
        "amount": Decimal(req.amount),
        "status": "pending",
        "paid_at": None,
        # отслеживаем количество проверок для симуляции задержки
        "check_counter": 0,
    }
    return {"payment_id": payment_id}


@router.post("/acquiring_check")
async def bank_acquiring_check(req: AcquiringCheckReq):
    """
    Эмулирует проверку статуса транзакции.
    Меняет статус с 'pending' на 'success' при втором запросе для симуляции задержки реального банка.
    """
    payment = mock_db.get(req.payment_id)
    if not payment:
        return {"error": "payment not found"}

    # Симулируем фоновую обработку (например, успех на вторую проверку)
    payment["check_counter"] = payment.get("check_counter", 0) + 1
    if payment["status"] == "pending" and payment["check_counter"] >= 2:
        payment["status"] = "success"
        payment["paid_at"] = datetime.datetime.utcnow().isoformat()

    return {
        "payment_id": payment["payment_id"],
        "amount": payment["amount"],
        "status": payment["status"],
        "paid_at": payment["paid_at"],
    }
