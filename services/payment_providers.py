from typing import Protocol
from domain.models import Payment
from domain.enums import PaymentStatus, PaymentType
from services.bank_client import BankAPIClient
from infrastructure.rabbitmq import publish_check_payment_task

class IPaymentProvider(Protocol):
    async def process_deposit(self, payment: Payment) -> Payment: ...
    async def process_refund(self, payment: Payment) -> Payment: ...

class CashPaymentProvider:
    async def process_deposit(self, payment: Payment) -> Payment:
        # Наличные обрабатываются мгновенно
        payment.status = PaymentStatus.success  # type: ignore
        return payment

    async def process_refund(self, payment: Payment) -> Payment:
        # Возврат наличных обрабатывается мгновенно
        payment.status = PaymentStatus.refunded  # type: ignore
        return payment

class AcquiringPaymentProvider:
    def __init__(self, bank_client: BankAPIClient):
        self.bank_client = bank_client

    async def process_deposit(self, payment: Payment) -> Payment:
        # Вызов API банка
        resp = await self.bank_client.acquiring_start(
            order_id=str(payment.order_id),
            amount=payment.amount  # type: ignore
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
        # Для эквайринга в реальной системе производится вызов эндпоинта возврата в банке.
        # В данной реализации возврат (refund) обрабатывается мгновенно.
        payment.status = PaymentStatus.refunded  # type: ignore
        return payment

class PaymentProviderFactory:
    def __init__(self, bank_client: BankAPIClient):
        self.bank_client = bank_client
        self.providers = {
            PaymentType.cash: CashPaymentProvider(),
            PaymentType.acquiring: AcquiringPaymentProvider(self.bank_client),
        }

    def get_provider(self, payment_type: PaymentType) -> IPaymentProvider:
        return self.providers[payment_type]  # type: ignore
