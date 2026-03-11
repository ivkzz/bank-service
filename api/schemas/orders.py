import uuid
from decimal import Decimal

from pydantic import BaseModel, Field

from domain.enums import OrderStatus


class OrderBase(BaseModel):
    """Базовая модель данных заказа."""

    amount: Decimal = Field(
        ...,
        gt=0,
        description="Итоговая сумма заказа. Должна быть больше нуля.",
        examples=[2500.00],
    )


class OrderCreate(OrderBase):
    """Модель для запроса на создание нового заказа."""


class OrderResponse(OrderBase):
    """Модель ответа, содержащая детали заказа."""

    id: uuid.UUID = Field(..., description="Уникальный идентификатор заказа в системе.")
    status: OrderStatus = Field(
        ...,
        description="Текущий статус оплаты заказа (not_paid, partially_paid, paid).",
    )

    class Config:
        from_attributes = True
