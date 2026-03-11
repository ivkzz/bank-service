import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from api.dependencies import get_payment_service
from api.schemas.orders import OrderCreate, OrderResponse
from api.schemas.payments import PaymentResponse
from services.payment_service import PaymentService

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создание нового заказа",
    description="Регистрирует новый заказ на указанную сумму в системе. Изначальный статус - not_paid.",
)
async def create_order(
    request: OrderCreate, service: PaymentService = Depends(get_payment_service)
):
    """
    Обрабатывает HTTP-запрос на создание нового заказа.
    """
    if request.amount <= 0:
        raise HTTPException(
            status_code=400, detail="Сумма заказа должна быть больше нуля"
        )
    order = await service.create_order(request.amount)
    return order


@router.get(
    "",
    response_model=List[OrderResponse],
    summary="Получение списка заказов",
    description="Возвращает список всех заказов в системе.",
)
async def list_orders(service: PaymentService = Depends(get_payment_service)):
    """
    Возвращает список всех заказов из базы данных.
    """
    orders = await service.get_orders()
    return orders


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    summary="Получение информации о заказе",
    description="Возвращает детальную информацию о заказе по его уникальному ID.",
)
async def get_order(
    order_id: uuid.UUID, service: PaymentService = Depends(get_payment_service)
):
    """
    Ищет и возвращает заказ по ID или генерирует ошибку 404, если он не найден.
    """
    order = await service.get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    return order


@router.get(
    "/{order_id}/payments",
    response_model=List[PaymentResponse],
    summary="Получение платежей заказа",
    description="Возвращает список всех транзакций (платежей), связанных с конкретным заказом.",
)
async def list_order_payments(
    order_id: uuid.UUID, service: PaymentService = Depends(get_payment_service)
):
    """
    Возвращает историю платежей, привязанных к данному ID заказа.
    """
    payments = await service.get_payments_by_order(order_id)
    return payments
