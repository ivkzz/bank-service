"""Тесты для проверки синхронизации статуса платежа с банковским шлюзом."""

import uuid
from decimal import Decimal

import pytest

from domain.enums import PaymentStatus, PaymentType
from domain.models import Order, Payment
from services.bank_client import AcquiringCheckResponse


@pytest.mark.asyncio
async def test_sync_external_payment_success(payment_service):
    """Проверяет успешное завершение синхронизации внешнего платежа."""
    payment_id = uuid.uuid4()
    order_id = uuid.uuid4()
    external_id = "ext-123"

    payment = Payment(
        id=payment_id,
        order_id=order_id,
        status=PaymentStatus.pending,
        type=PaymentType.acquiring,
    )
    order = Order(id=order_id, amount=Decimal("100.00"))

    payment_service.payment_repo.get_by_id.return_value = payment
    payment_service.order_repo.get_by_id.return_value = order

    # Мок успешного ответа от банка
    payment_service.bank_client.acquiring_check.return_value = AcquiringCheckResponse(
        status="success", payment_id=external_id
    )

    result = await payment_service.sync_external_payment(payment_id, external_id)

    assert result is True
    assert payment.status == PaymentStatus.success
    payment_service.session.commit.assert_called_once()


@pytest.mark.asyncio
async def test_sync_external_payment_pending(payment_service):
    """Проверяет, что процесс остается pending, если статус от банка pending."""
    payment_id = uuid.uuid4()
    external_id = "ext-123"

    payment = Payment(
        id=payment_id, status=PaymentStatus.pending, type=PaymentType.acquiring
    )
    payment_service.payment_repo.get_by_id.return_value = payment

    # Мок ответа банка - всё ещё в обработке (нет финального статуса)
    payment_service.bank_client.acquiring_check.return_value = AcquiringCheckResponse(
        status="pending", payment_id=external_id
    )

    result = await payment_service.sync_external_payment(payment_id, external_id)

    assert result is False
    assert payment.status == PaymentStatus.pending
    payment_service.session.rollback.assert_called_once()


@pytest.mark.asyncio
async def test_sync_external_payment_error(payment_service):
    """Проверяет, что процесс откатывается/остается pending при ошибке сети от банка."""
    payment_id = uuid.uuid4()
    external_id = "ext-123"

    payment = Payment(
        id=payment_id, status=PaymentStatus.pending, type=PaymentType.acquiring
    )
    payment_service.payment_repo.get_by_id.return_value = payment

    # Мок ошибки от банка (сетевая проблема)
    payment_service.bank_client.acquiring_check.return_value = AcquiringCheckResponse(
        error="Network timeout"
    )

    result = await payment_service.sync_external_payment(payment_id, external_id)

    assert result is False
    assert payment.status == PaymentStatus.pending
    payment_service.session.rollback.assert_called_once()
