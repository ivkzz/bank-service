import uuid
from decimal import Decimal
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from domain.models import Order, Payment
from domain.enums import OrderStatus, PaymentStatus, PaymentType
from infrastructure.repositories import OrderRepository, PaymentRepository
from services.payment_providers import PaymentProviderFactory
from services.bank_client import BankAPIClient

class PaymentService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.order_repo = OrderRepository(session)
        self.payment_repo = PaymentRepository(session)
        self.bank_client = BankAPIClient()
        self.provider_factory = PaymentProviderFactory(self.bank_client)

    async def create_order(self, amount: Decimal) -> Order:
        order = Order(amount=amount)
        await self.order_repo.create(order)
        await self.session.commit()
        return order

    async def get_order(self, order_id: uuid.UUID) -> Optional[Order]:
        return await self.order_repo.get_by_id(order_id)

    async def get_orders(self) -> List[Order]:
        return await self.order_repo.list_all()

    async def get_payments_by_order(self, order_id: uuid.UUID) -> List[Payment]:
        return await self.payment_repo.get_by_order_id(order_id)

    async def deposit(self, order_id: uuid.UUID, amount: Decimal, payment_type: PaymentType) -> Payment:
        """
        Инициирует процесс внесения средств по заказу.

        Блокирует запись заказа для предотвращения состояния гонки (race conditions).
        Проверяет, чтобы сумма успешных и ожидающих платежей (за вычетом возвратов) 
        не превысила общую стоимость заказа.
        """
        # Блокируем заказ на время обработки для соблюдения консистентности (SELECT ... FOR UPDATE)
        order = await self.order_repo.get_by_id(order_id, lock_for_update=True)
        if not order:
            raise ValueError("Заказ не найден")

        # Получаем текущие транзакции для проверки доступности суммы
        current_payments = await self.payment_repo.get_by_order_id(order_id)
        
        # Суммируем успешные и находящиеся в обработке депозиты
        total_paid_or_pending = sum(
            p.amount for p in current_payments 
            if p.status in [PaymentStatus.success, PaymentStatus.pending]
        )
        total_refunded = sum(
            p.amount for p in current_payments
            if p.status == PaymentStatus.refunded
        )
        net_paid_or_pending = total_paid_or_pending - total_refunded

        if net_paid_or_pending + amount > order.amount:
            raise ValueError(f"Сумма платежей не может превышать сумму заказа ({order.amount})")

        payment = Payment(
            order_id=order.id,
            amount=amount,
            type=payment_type,
            status=PaymentStatus.pending # Изначальный статус до обработки провайдером
        )
        await self.payment_repo.create(payment)

        provider = self.provider_factory.get_provider(payment_type)
        payment = await provider.process_deposit(payment)
        
        await self.recalculate_order_status(order)
        await self.session.commit()
        return payment

    async def refund(self, payment_id: uuid.UUID, amount: Decimal) -> Payment:
        """
        Инициирует возврат средств для указанного платежа.
        """
        payment = await self.payment_repo.get_by_id(payment_id, lock_for_update=True)
        if not payment:
            raise ValueError("Платеж не найден")
        if payment.status != PaymentStatus.success:
            raise ValueError(f"Невозможно оформить возврат для платежа в статусе {payment.status}")
        if amount > payment.amount:  # type: ignore
            raise ValueError("Сумма возврата превышает сумму исходного платежа")

        # В реальной системе частичные возвраты могут означать создание дочернего платежа или распределение сумм.
        # В данной реализации мы обрабатываем возврат на всю сумму или предполагаем точное совпадение.
        provider = self.provider_factory.get_provider(payment.type)  # type: ignore
        payment = await provider.process_refund(payment)
        
        order = await self.order_repo.get_by_id(payment.order_id, lock_for_update=True)  # type: ignore
        if order:
            await self.recalculate_order_status(order)
        await self.session.commit()
        return payment

    async def sync_external_payment(self, payment_id: uuid.UUID, external_id: str) -> bool:
        """
        Синхронизирует статус транзакции с внешним платежным шлюзом.
        Возвращает True, если статус окончательно определен, или False, 
        если необходима повторная проверка позднее.
        """
        payment = await self.payment_repo.get_by_id(payment_id, lock_for_update=True)
        if not payment or payment.status != PaymentStatus.pending:
            return True # Синхронизация не требуется

        resp = await self.bank_client.acquiring_check(external_id)
        if resp.error:
            # В случае кратковременных проблем с сетью рекомендуется повторная проверка
            if resp.error == "payment not found":
                payment.status = PaymentStatus.failed  # type: ignore
            else:
                # Откатываем транзакцию перед повторной попыткой
                await self.session.rollback()
                return False 
        elif resp.status == "success":
            payment.status = PaymentStatus.success  # type: ignore
        elif resp.status == "failed":
            payment.status = PaymentStatus.failed  # type: ignore
        else:
            # Платеж все еще находится в обработке на стороне шлюза
            await self.session.rollback()
            return False

        # Окончательный статус установлен — пересчитываем статус заказа
        order = await self.order_repo.get_by_id(payment.order_id, lock_for_update=True)  # type: ignore
        if order:
            await self.recalculate_order_status(order)
        await self.session.commit()
        return True

    async def recalculate_order_status(self, order: Order):
        current_payments = await self.payment_repo.get_by_order_id(order.id)  # type: ignore
        
        # Только успешные платежи (не возвращенные) считаются в оплату
        net_paid = sum(p.amount for p in current_payments if p.status == PaymentStatus.success)

        if net_paid >= order.amount:  # type: ignore
            order.status = OrderStatus.paid  # type: ignore
        elif net_paid > 0:
            order.status = OrderStatus.partially_paid  # type: ignore
        else:
            order.status = OrderStatus.not_paid  # type: ignore
