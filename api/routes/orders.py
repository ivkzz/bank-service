from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
import uuid
from api.schemas.orders import OrderCreate, OrderResponse
from api.schemas.payments import PaymentResponse
from api.dependencies import get_payment_service
from services.payment_service import PaymentService

router = APIRouter(prefix="/orders", tags=["Orders"])

@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    request: OrderCreate,
    service: PaymentService = Depends(get_payment_service)
):
    if request.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    order = await service.create_order(request.amount)
    return order

@router.get("", response_model=List[OrderResponse])
async def list_orders(
    service: PaymentService = Depends(get_payment_service)
):
    orders = await service.get_orders()
    return orders

@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: uuid.UUID,
    service: PaymentService = Depends(get_payment_service)
):
    order = await service.get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@router.get("/{order_id}/payments", response_model=List[PaymentResponse])
async def list_order_payments(
    order_id: uuid.UUID,
    service: PaymentService = Depends(get_payment_service)
):
    payments = await service.get_payments_by_order(order_id)
    return payments
