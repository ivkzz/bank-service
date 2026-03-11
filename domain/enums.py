"""Перечисления (Enums) для использования в моделях и схемах."""

import enum


# pylint: disable=invalid-name
class OrderStatus(str, enum.Enum):
    """Статусы заказа"""

    not_paid = "not_paid"  # Не оплачен
    partially_paid = "partially_paid"  # Частично оплачен
    paid = "paid"  # Оплачен


class PaymentType(str, enum.Enum):
    """Типы платежей"""

    cash = "cash"  # Наличные
    acquiring = "acquiring"  # Эквайринг (банковская карта)


class PaymentStatus(str, enum.Enum):
    """Статусы платежей"""

    pending = "pending"  # В процессе (ожидает подтверждения от банка)
    success = "success"  # Успешно завершен
    failed = "failed"  # Ошибка платежа
    refunded = "refunded"  # Возвращен
