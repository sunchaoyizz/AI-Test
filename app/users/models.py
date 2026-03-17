from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database.base import Base


class User(Base):
    __tablename__ = "users"  # 表名
    
    id = Column(Integer, primary_key=True, index=True)  # 用户ID，主键
    username = Column(String(50), unique=True, index=True, nullable=False)  # 用户名，唯一
    email = Column(String(255), unique=True, index=True, nullable=False)  # 邮箱，唯一
    hashed_password = Column(String(255), nullable=False)  # 哈希后的密码
    is_active = Column(Boolean, default=True)  # 是否激活
    is_admin = Column(Boolean, default=False)  # 是否为管理员
    created_at = Column(DateTime(timezone=True), server_default=func.now())  # 创建时间
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())  # 更新时间
    
    # 关系
    payments = relationship("Payment", back_populates="user")  # 与支付记录的关系
    ai_requests = relationship("AIRequest", back_populates="user")  # 与AI请求的关系
