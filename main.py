from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config.settings import settings
from app.users.routes import router as users_router
from app.payments.routes import router as payments_router
from app.ai.routes import router as ai_router
from app.database.base import Base
from app.database.session import engine

# 初始化FastAPI应用
app = FastAPI(
    title=settings.app_name,  # 应用名称
    version=settings.app_version,  # 应用版本
    description=settings.app_description  # 应用描述
)

# 配置CORS (跨域资源共享)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中应该设置具体的域名，而不是使用通配符
    allow_credentials=True,  # 允许携带凭证
    allow_methods=["*"],  # 允许所有HTTP方法
    allow_headers=["*"],  # 允许所有HTTP头
)

# 注册路由
app.include_router(users_router, prefix="/api")  # 用户管理路由
app.include_router(payments_router, prefix="/api")  # 支付管理路由
app.include_router(ai_router, prefix="/api")  # AI相关路由

# 根路径 - 应用的主页
@app.get("/")
async def root():
    return {
        "message": "Welcome to FastAPI Project",
        "version": settings.app_version,
        "docs": "/docs"  # API文档地址
    }

# 健康检查 - 用于监控应用状态
@app.get("/health")
async def health_check():
    return {"status": "healthy"}

# 启动时创建数据库表
@app.on_event("startup")
async def startup_event():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
