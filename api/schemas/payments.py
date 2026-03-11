from pydantic import BaseModel, Field
from decimal import Decimal
import uuid
from typing import Optional
from domain.enums import PaymentType, PaymentStatus

class PaymentDepositRequest(BaseModel):
    """Модель запроса на внесение средств по заказу."""
    amount: Decimal = Field(..., gt=0, description="Сумма платежа. Должна быть больше нуля.", examples=[1500.00])
    type: PaymentType = Field(..., description="Способ оплаты (например, cash - наличные, acquiring - банковская карта).")

class PaymentRefundRequest(BaseModel):
    """Модель запроса на возврат средств по платежу."""
    amount: Decimal = Field(..., gt=0, description="Сумма возврата. Должна быть больше нуля и не превышать сумму исходного платежа.", examples=[500.00])

class PaymentResponse(BaseModel):
    """Модель ответа, содержащая детали платежной операции."""
    id: uuid.UUID = Field(..., description="Уникальный идентификатор платежа во внутренней системе.")
    order_id: uuid.UUID = Field(..., description="Идентификатор заказа, к которому относится данный платеж.")
    amount: Decimal = Field(..., description="Сумма платежной операции.")
    type: PaymentType = Field(..., description="Способ оплаты (наличные/эквайринг).")
    status: PaymentStatus = Field(..., description="Текущий статус платежа (pending, succeeded, failed, refunded).")
    external_id: Optional[str] = Field(None, description="Уникальный идентификатор операции на стороне платежного шлюза (если применимо).")

    class Config:
        from_attributes = True
