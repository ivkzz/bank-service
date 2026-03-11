import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from api.dependencies import get_payment_service
from api.schemas.payments import (
    PaymentDepositRequest,
    PaymentRefundRequest,
    PaymentResponse,
)
from services.payment_service import PaymentService

router = APIRouter(prefix="/orders", tags=["Payments"])


@router.post(
    "/{order_id}/payments/deposit",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Эмуляция внесения средств",
    description="Создает платеж для определенного заказа. Поддерживает наличные (сразу оплачено) или эквайринг (асинхронная проверка).",
)
async def create_deposit(
    order_id: uuid.UUID,
    request: PaymentDepositRequest,
    service: PaymentService = Depends(get_payment_service),
):
    """
    Обрабатывает запрос на создание платежа по заказу.
    """
    if request.amount <= 0:
        raise HTTPException(status_code=400, detail="Сумма должна быть положительной")
    try:
        payment = await service.deposit(order_id, request.amount, request.type)
        return payment
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.post(
    "/{order_id}/payments/{payment_id}/refund",
    response_model=PaymentResponse,
    summary="Оформление возврата платежа",
    description="Производит частичный или полный возврат по успешно проведенному платежу.",
)
async def create_refund(
    order_id: uuid.UUID,
    payment_id: uuid.UUID,
    request: PaymentRefundRequest,
    service: PaymentService = Depends(get_payment_service),
):
    """
    Обрабатывает запрос на возврат средств для указанного платежа.
    """
    if request.amount <= 0:
        raise HTTPException(status_code=400, detail="Сумма должна быть положительной")

    # Проверяем, принадлежит ли платеж данному заказу
    # Это дополнительная мера обеспечения целостности данных
    try:
        payment = await service.refund(payment_id, request.amount)
        if payment.order_id != order_id:
            raise HTTPException(
                status_code=400, detail="Платеж не связан с указанным заказом"
            )
        return payment
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
