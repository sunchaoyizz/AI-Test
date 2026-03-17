import uuid
from typing import Optional, Dict, Any
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config.settings import settings
from app.payments.models import Payment, PaymentStatus, PaymentMethod
from app.payments.schemas import PaymentCreate, PaymentUpdate


class PaymentService:
    @staticmethod
    async def create_payment(db: AsyncSession, payment_data: PaymentCreate, user_id: int) -> Dict[str, Any]:
        """创建支付记录并生成支付链接"""
        # 生成订单号（如果没有提供）
        order_id = payment_data.order_id or f"ORD{uuid.uuid4().hex[:12].upper()}"
        
        # 检查订单号是否已存在
        result = await db.execute(select(Payment).where(Payment.order_id == order_id))
        existing_payment = result.scalars().first()
        if existing_payment:
            raise HTTPException(status_code=400, detail="Order ID already exists")
        
        # 创建支付记录
        db_payment = Payment(
            user_id=user_id,
            order_id=order_id,
            amount=payment_data.amount,
            method=payment_data.method,
            status=PaymentStatus.PENDING
        )
        db.add(db_payment)
        await db.commit()
        await db.refresh(db_payment)
        
        # 根据支付方式生成支付链接
        if payment_data.method == PaymentMethod.ALIPAY:
            pay_url = PaymentService._generate_alipay_url(db_payment)
        elif payment_data.method == PaymentMethod.WECHAT:
            pay_url = PaymentService._generate_wechat_url(db_payment)
        else:
            raise HTTPException(status_code=400, detail="Unsupported payment method")
        
        return {
            "payment_id": db_payment.id,
            "order_id": db_payment.order_id,
            "pay_url": pay_url,
            "method": db_payment.method
        }
    
    @staticmethod
    def _generate_alipay_url(payment: Payment) -> str:
        """生成支付宝支付链接"""
        # 实际项目中，这里应该调用支付宝SDK生成支付链接
        # 这里只是模拟生成一个支付链接
        return f"https://openapi.alipaydev.com/gateway.do?order_id={payment.order_id}&amount={payment.amount}"
    
    @staticmethod
    def _generate_wechat_url(payment: Payment) -> str:
        """生成微信支付链接"""
        # 实际项目中，这里应该调用微信支付SDK生成支付链接
        # 这里只是模拟生成一个支付链接
        return f"weixin://wxpay/bizpayurl?order_id={payment.order_id}&amount={payment.amount}"
    
    @staticmethod
    async def get_payment(db: AsyncSession, payment_id: int) -> Optional[Payment]:
        """根据ID获取支付记录"""
        result = await db.execute(select(Payment).where(Payment.id == payment_id))
        return result.scalars().first()
    
    @staticmethod
    async def get_payment_by_order_id(db: AsyncSession, order_id: str) -> Optional[Payment]:
        """根据订单号获取支付记录"""
        result = await db.execute(select(Payment).where(Payment.order_id == order_id))
        return result.scalars().first()
    
    @staticmethod
    async def update_payment(db: AsyncSession, payment_id: int, payment_update: PaymentUpdate) -> Optional[Payment]:
        """更新支付记录"""
        db_payment = await PaymentService.get_payment(db, payment_id)
        if not db_payment:
            return None
        
        update_data = payment_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_payment, field, value)
        
        await db.commit()
        await db.refresh(db_payment)
        return db_payment
    
    @staticmethod
    async def process_payment_callback(db: AsyncSession, order_id: str, transaction_id: str, status: PaymentStatus) -> Optional[Payment]:
        """处理支付回调"""
        db_payment = await PaymentService.get_payment_by_order_id(db, order_id)
        if not db_payment:
            return None
        
        db_payment.transaction_id = transaction_id
        db_payment.status = status
        
        await db.commit()
        await db.refresh(db_payment)
        return db_payment
    
    @staticmethod
    async def refund_payment(db: AsyncSession, payment_id: int, refund_amount: float) -> Optional[Payment]:
        """处理退款"""
        db_payment = await PaymentService.get_payment(db, payment_id)
        if not db_payment:
            return None
        
        if db_payment.status != PaymentStatus.SUCCESS:
            raise HTTPException(status_code=400, detail="Only successful payments can be refunded")
        
        if refund_amount > db_payment.amount:
            raise HTTPException(status_code=400, detail="Refund amount cannot exceed payment amount")
        
        # 实际项目中，这里应该调用支付平台的退款接口
        # 这里只是模拟退款操作
        refund_id = f"REF{uuid.uuid4().hex[:12].upper()}"
        
        db_payment.status = PaymentStatus.REFUNDED
        db_payment.refund_id = refund_id
        
        await db.commit()
        await db.refresh(db_payment)
        return db_payment
