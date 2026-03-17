from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from enum import Enum


class PaymentStatus(str, Enum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    REFUNDED = "refunded"


class PaymentMethod(str, Enum):
    ALIPAY = "alipay"
    WECHAT = "wechat"


class PaymentBase(BaseModel):
    amount: float = Field(..., gt=0)
    method: PaymentMethod
    order_id: str = Field(..., min_length=1, max_length=100)


class PaymentCreate(PaymentBase):
    pass


class PaymentUpdate(BaseModel):
    status: Optional[PaymentStatus] = None
    transaction_id: Optional[str] = None
    refund_id: Optional[str] = None


class PaymentInDB(PaymentBase):
    id: int
    user_id: int
    status: PaymentStatus
    transaction_id: Optional[str] = None
    refund_id: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class Payment(PaymentInDB):
    pass


class PaymentCreateResponse(BaseModel):
    payment_id: int
    order_id: str
    pay_url: str
    method: PaymentMethod


class PaymentCallback(BaseModel):
    order_id: str
    transaction_id: str
    status: PaymentStatus
