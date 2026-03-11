"""Фабрика и провайдеры для обработки платежей."""

from typing import Protocol

from domain.enums import PaymentStatus, PaymentType
from domain.models import Payment
from infrastructure.rabbitmq import publish_check_payment_task
from services.bank_client import BankAPIClient


class IPaymentProvider(Protocol):
    """Общий интерфейс (протокол) для платежных провайдеров."""

    async def process_deposit(self, payment: Payment) -> Payment:
        """Обрабатывает входящий платеж."""
        pass

    async def process_refund(self, payment: Payment) -> Payment:
        """Обрабатывает возврат средств."""
        pass


class CashPaymentProvider:
    """Провайдер для обработки платежей наличными."""

    async def process_deposit(self, payment: Payment) -> Payment:
        """Устанавливает статус 'success' (Наличные обрабатываются мгновенно)."""
        payment.status = PaymentStatus.success  # type: ignore
        return payment

    async def process_refund(self, payment: Payment) -> Payment:
        """Устанавливает статус 'refunded' (Возврат наличных обрабатывается мгновенно)."""
        payment.status = PaymentStatus.refunded  # type: ignore
        return payment


class AcquiringPaymentProvider:
    """Провайдер для обработки платежей через банковский эквайринг."""

    def __init__(self, bank_client: BankAPIClient):
        self.bank_client = bank_client

    async def process_deposit(self, payment: Payment) -> Payment:
        """
        Начинает процесс оплаты через банк и публикует задачу
        на проверку статуса в очередь (RabbitMQ).
        Оставляет платеж в статусе 'pending'.
        """
        # Вызов API банка
        resp = await self.bank_client.acquiring_start(
            order_id=str(payment.order_id), amount=payment.amount  # type: ignore
        )
        if resp.success and resp.payment_id:
            payment.external_id = resp.payment_id  # type: ignore
            payment.status = PaymentStatus.pending  # type: ignore
            # Мы не блокируем выполнение, ожидая подтверждения, а инициируем фоновую проверку
            await publish_check_payment_task(str(payment.id), payment.external_id)  # type: ignore
        else:
            payment.status = PaymentStatus.failed  # type: ignore
            # Здесь можно было бы сохранять ошибку в метаданных платежа

        return payment

    async def process_refund(self, payment: Payment) -> Payment:
        """
        Обрабатывает возврат средств. Для эквайринга в реальной системе производится вызов
        эндпоинта возврата в банке. В данной реализации возврат (refund) обрабатывается мгновенно.
        """
        payment.status = PaymentStatus.refunded  # type: ignore
        return payment


class PaymentProviderFactory:
    """Фабрика для получения платежного провайдера по выбранному типу (Cash / Acquiring)."""

    def __init__(self, bank_client: BankAPIClient):
        self.bank_client = bank_client
        self.providers = {
            PaymentType.cash: CashPaymentProvider(),
            PaymentType.acquiring: AcquiringPaymentProvider(self.bank_client),
        }

    def get_provider(self, payment_type: PaymentType) -> IPaymentProvider:
        """Возвращает экземпляр провайдера в зависимости от типа платежа."""
        return self.providers[payment_type]  # type: ignore
