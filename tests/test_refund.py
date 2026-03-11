"""Тесты для проверки логики возврата средств."""

import uuid
from decimal import Decimal
from unittest.mock import AsyncMock

import pytest

from domain.enums import OrderStatus, PaymentStatus, PaymentType
from domain.models import Order, Payment


@pytest.mark.asyncio
async def test_refund_success(payment_service):
    """Проверяет успешный частичный/полный возврат средств через mock-провайдера."""
    payment_id = uuid.uuid4()
    order_id = uuid.uuid4()
    payment = Payment(
        id=payment_id,
        order_id=order_id,
        amount=Decimal("50.00"),
        status=PaymentStatus.success,
        type=PaymentType.cash,
    )
    order = Order(id=order_id, amount=Decimal("100.00"), status=OrderStatus.paid)

    payment_service.payment_repo.get_by_id.return_value = payment
    payment_service.order_repo.get_by_id.return_value = order

    mock_provider = AsyncMock()

    # Эмулируем статус возвращенного платежа
    async def mock_process_refund(p):
        p.status = PaymentStatus.refunded
        return p

    mock_provider.process_refund.side_effect = mock_process_refund
    payment_service.provider_factory.get_provider.return_value = mock_provider

    refunded_payment = await payment_service.refund(payment_id, Decimal("50.00"))

    assert refunded_payment.status == PaymentStatus.refunded
    payment_service.session.commit.assert_called_once()


@pytest.mark.asyncio
async def test_refund_exceeds_amount(payment_service):
    """Проверяет выброс ошибки при попытке вернуть сумму больше исходного платежа."""
    payment_id = uuid.uuid4()
    payment = Payment(
        id=payment_id, amount=Decimal("50.00"), status=PaymentStatus.success
    )
    payment_service.payment_repo.get_by_id.return_value = payment

    with pytest.raises(
        ValueError, match="Сумма возврата превышает сумму исходного платежа"
    ):
        await payment_service.refund(payment_id, Decimal("100.00"))


@pytest.mark.asyncio
async def test_refund_wrong_status(payment_service):
    """Проверяет выброс ошибки при попытке возврата неоплаченного (pending) платежа."""
    payment_id = uuid.uuid4()
    payment = Payment(
        id=payment_id, amount=Decimal("50.00"), status=PaymentStatus.pending
    )
    payment_service.payment_repo.get_by_id.return_value = payment

    with pytest.raises(
        ValueError,
        match="Невозможно оформить возврат для платежа в статусе PaymentStatus.pending",
    ):
        await payment_service.refund(payment_id, Decimal("50.00"))
