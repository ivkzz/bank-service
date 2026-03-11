"""Тесты для логики депозитов платежей."""

import uuid
from decimal import Decimal
from unittest.mock import AsyncMock

import pytest

from domain.enums import OrderStatus, PaymentStatus, PaymentType
from domain.models import Order, Payment


@pytest.mark.asyncio
async def test_deposit_cash_success(payment_service):
    """Проверяет успешное создание депозита с типом cash."""
    order_id = uuid.uuid4()
    order = Order(id=order_id, amount=Decimal("100.00"), status=OrderStatus.not_paid)
    payment_service.order_repo.get_by_id.return_value = order
    payment_service.payment_repo.get_by_order_id.return_value = []

    mock_provider = AsyncMock()
    mock_provider.process_deposit.side_effect = lambda p: p
    payment_service.provider_factory.get_provider.return_value = mock_provider

    payment = await payment_service.deposit(
        order_id, Decimal("50.00"), PaymentType.cash
    )

    assert payment.amount == Decimal("50.00")
    assert payment.order_id == order_id
    payment_service.payment_repo.create.assert_called_once()
    payment_service.session.commit.assert_called_once()


@pytest.mark.asyncio
async def test_deposit_exceeds_order_amount(payment_service):
    """Проверяет выброс ошибки при попытке сделать депозит больше суммы заказа."""
    order_id = uuid.uuid4()
    order = Order(id=order_id, amount=Decimal("100.00"), status=OrderStatus.not_paid)
    payment_service.order_repo.get_by_id.return_value = order

    existing_payment = Payment(amount=Decimal("80.00"), status=PaymentStatus.success)
    payment_service.payment_repo.get_by_order_id.return_value = [existing_payment]

    with pytest.raises(
        ValueError, match="Сумма платежей не может превышать сумму заказа"
    ):
        await payment_service.deposit(order_id, Decimal("30.00"), PaymentType.cash)
