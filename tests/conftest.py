import pytest
from unittest.mock import AsyncMock, MagicMock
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
    service.bank_client = AsyncMock()
    return service
