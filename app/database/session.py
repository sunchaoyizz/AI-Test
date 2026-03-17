from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config.settings import settings


# 创建异步数据库引擎
engine = create_async_engine(
    settings.database_url  # 数据库连接字符串
)

# 创建异步会话工厂
AsyncSessionLocal = sessionmaker(
    engine, 
    class_=AsyncSession,
    autocommit=False,  # 不自动提交
    autoflush=False,  # 不自动刷新
)


# 依赖项函数，用于获取数据库会话
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session  # 生成会话供请求使用
        finally:
            await session.close()  # 确保会话最终被关闭
