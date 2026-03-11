"""Общие фикстуры для тестирования приложения."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from services.payment_service import PaymentService


@pytest.fixture
def mock_session():
    """Создает мок для сессии базы данных."""
    return AsyncMock()


# pylint: disable=redefined-outer-name
@pytest.fixture
def payment_service(mock_session):
    """Инициализирует PaymentService с замоканными репозиториями."""
    service = PaymentService(mock_session)
    service.order_repo = AsyncMock()
    service.payment_repo = AsyncMock()
    # Мокаем фабрику провайдеров
    service.provider_factory = MagicMock()
    service.bank_client = AsyncMock()
    return service
