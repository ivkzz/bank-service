"""Тесты для проверки логики пересчета статуса заказа."""

import uuid
from decimal import Decimal

import pytest

from domain.enums import OrderStatus, PaymentStatus
from domain.models import Order, Payment


@pytest.mark.asyncio
async def test_recalculate_order_status_paid(payment_service):
    """Проверяет пересчет статуса заказа в paid (оплачен полностью)."""
    order = Order(
        id=uuid.uuid4(), amount=Decimal("100.00"), status=OrderStatus.not_paid
    )
    payments = [
        Payment(amount=Decimal("60.00"), status=PaymentStatus.success),
        Payment(amount=Decimal("40.00"), status=PaymentStatus.success),
    ]
    payment_service.payment_repo.get_by_order_id.return_value = payments

    await payment_service.recalculate_order_status(order)
    assert order.status == OrderStatus.paid


@pytest.mark.asyncio
async def test_recalculate_order_status_partially_paid(payment_service):
    """Проверяет пересчет статуса заказа в partially_paid (оплачен частично)."""
    order = Order(
        id=uuid.uuid4(), amount=Decimal("100.00"), status=OrderStatus.not_paid
    )
    payments = [
        Payment(amount=Decimal("50.00"), status=PaymentStatus.success),
        Payment(amount=Decimal("20.00"), status=PaymentStatus.refunded),
    ]
    payment_service.payment_repo.get_by_order_id.return_value = payments

    await payment_service.recalculate_order_status(order)
    assert order.status == OrderStatus.partially_paid
