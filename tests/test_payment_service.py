import pytest
import uuid
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock
from domain.models import Order, Payment
from domain.enums import OrderStatus, PaymentStatus, PaymentType
from services.payment_service import PaymentService

@pytest.fixture
def mock_session():
    return AsyncMock()

@pytest.fixture
def payment_service(mock_session):
    service = PaymentService(mock_session)
    service.order_repo = AsyncMock()
    service.payment_repo = AsyncMock()
    # Мокаем фабрику провайдеров
    service.provider_factory = MagicMock()
    return service

@pytest.mark.asyncio
async def test_recalculate_order_status_paid(payment_service):
    # Setup
    order = Order(id=uuid.uuid4(), amount=Decimal("100.00"), status=OrderStatus.not_paid)
    payments = [
        Payment(amount=Decimal("60.00"), status=PaymentStatus.success),
        Payment(amount=Decimal("40.00"), status=PaymentStatus.success),
    ]
    payment_service.payment_repo.get_by_order_id.return_value = payments

    # Execute
    await payment_service.recalculate_order_status(order)

    # Assert
    assert order.status == OrderStatus.paid

@pytest.mark.asyncio
async def test_recalculate_order_status_partially_paid(payment_service):
    # Setup
    order = Order(id=uuid.uuid4(), amount=Decimal("100.00"), status=OrderStatus.not_paid)
    payments = [
        Payment(amount=Decimal("50.00"), status=PaymentStatus.success),
        Payment(amount=Decimal("20.00"), status=PaymentStatus.refunded),
    ]
    payment_service.payment_repo.get_by_order_id.return_value = payments

    # Execute
    await payment_service.recalculate_order_status(order)

    # Assert
    assert order.status == OrderStatus.partially_paid

@pytest.mark.asyncio
async def test_deposit_cash_success(payment_service):
    # Setup
    order_id = uuid.uuid4()
    order = Order(id=order_id, amount=Decimal("100.00"), status=OrderStatus.not_paid)
    payment_service.order_repo.get_by_id.return_value = order
    payment_service.payment_repo.get_by_order_id.return_value = []
    
    mock_provider = AsyncMock()
    mock_provider.process_deposit.side_effect = lambda p: p # Возвращаем тот же платеж
    payment_service.provider_factory.get_provider.return_value = mock_provider

    # Execute
    payment = await payment_service.deposit(order_id, Decimal("50.00"), PaymentType.cash)

    # Assert
    assert payment.amount == Decimal("50.00")
    assert payment.order_id == order_id
    payment_service.payment_repo.create.assert_called_once()
    payment_service.session.commit.assert_called_once()
