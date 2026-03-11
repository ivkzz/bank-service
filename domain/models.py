"""Модели базы данных проекта (SQLAlchemy)."""

import asyncio
import sys
import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from core.database import Base
from domain.enums import OrderStatus, PaymentStatus, PaymentType

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


class Order(Base):
    """
    Модель базы данных для хранения информации о заказах.
    """

    __tablename__ = "orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    amount = Column(Numeric(10, 2), nullable=False)
    status = Column(SQLEnum(OrderStatus), default=OrderStatus.not_paid, nullable=False)  # type: ignore
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    payments = relationship(
        "Payment", back_populates="order", cascade="all, delete-orphan"
    )


class Payment(Base):
    """
    Модель базы данных для хранения информации о транзакциях (платежах),
    привязанных к конкретному заказу.
    """

    __tablename__ = "payments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    type = Column(SQLEnum(PaymentType), nullable=False)  # type: ignore
    status = Column(SQLEnum(PaymentStatus), nullable=False)  # type: ignore
    external_id = Column(String, nullable=True)  # ID of the payment in the bank
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    order = relationship("Order", back_populates="payments")
