from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.database.session import get_db
from app.users.models import User
from app.users.auth import get_current_active_user
from app.payments.models import Payment
from app.payments.schemas import (
    Payment as PaymentSchema, PaymentCreate, PaymentUpdate, 
    PaymentCreateResponse, PaymentCallback
)
from app.payments.services import PaymentService


router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("/", response_model=PaymentCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_payment(
    payment: PaymentCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    payment_data = await PaymentService.create_payment(db, payment, current_user.id)
    return payment_data


@router.get("/me", response_model=List[PaymentSchema])
async def get_my_payments(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Payment).where(Payment.user_id == current_user.id).offset(skip).limit(limit))
    payments = result.scalars().all()
    return payments


@router.get("/", response_model=List[PaymentSchema])
async def get_all_payments(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    # 只有管理员可以查看所有支付
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    result = await db.execute(select(Payment).offset(skip).limit(limit))
    payments = result.scalars().all()
    return payments


@router.get("/{payment_id}", response_model=PaymentSchema)
async def get_payment(
    payment_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    payment = await PaymentService.get_payment(db, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    # 只有支付所属用户或管理员可以查看
    if payment.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    return payment


@router.post("/callback")
async def payment_callback(
    callback_data: PaymentCallback,
    db: AsyncSession = Depends(get_db)
):
    payment = await PaymentService.process_payment_callback(
        db,
        callback_data.order_id,
        callback_data.transaction_id,
        callback_data.status
    )
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    return {"status": "success", "message": "Payment callback processed"}


@router.post("/{payment_id}/refund")
async def refund_payment(
    payment_id: int,
    refund_amount: float,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    payment = await PaymentService.get_payment(db, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    # 只有支付所属用户或管理员可以退款
    if payment.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    refunded_payment = await PaymentService.refund_payment(db, payment_id, refund_amount)
    return {"status": "success", "message": "Payment refunded", "payment": refunded_payment}
