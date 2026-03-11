from pydantic import BaseModel
from decimal import Decimal
import uuid
from domain.enums import OrderStatus

class OrderBase(BaseModel):
    """Базовая схема заказа"""
    amount: Decimal

class OrderCreate(OrderBase):
    """Схема для создания заказа"""
    pass

class OrderResponse(OrderBase):
    """Схема для ответа с данными заказа"""
    id: uuid.UUID
    status: OrderStatus

    class Config:
        from_attributes = True
