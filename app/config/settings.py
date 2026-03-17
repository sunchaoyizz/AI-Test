from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # 应用配置
    app_name: str = "FastAPI Project"  # 应用名称
    app_version: str = "1.0.0"  # 应用版本
    app_description: str = "A modular FastAPI project with user management, payment integration, and AI capabilities"  # 应用描述
    
    # 数据库配置
    database_url: str  # 数据库连接字符串
    
    # 安全配置
    secret_key: str  # JWT签名密钥
    algorithm: str = "HS256"  # JWT算法
    access_token_expire_minutes: int = 30  # 访问令牌过期时间（分钟）
    
    # 豆包大模型配置
    doubao_api_key: str  # 豆包API密钥
    doubao_model: str = "doubao-pro-1.5"  # 豆包模型名称
    
    # 即梦AI配置
    jimeng_access_key: str  # 火山引擎AK
    jimeng_secret_key: str  # 火山引擎SK
    jimeng_api_url: str = "https://visual.cn-beijing.volcengineapi.com"  # 即梦AI文生图API地址
    jimeng_api_action: str = "CVProcess"  # 文生图接口
    jimeng_api_version: str = "2022-08-31"  # API版本
    jimeng_api_region: str = "cn-beijing"  # 区域
    jimeng_api_service: str = "cv"  # 服务类型
    
    # 支付宝配置
    alipay_app_id: str  # 支付宝应用ID
    alipay_private_key: str  # 支付宝私钥
    alipay_public_key: str  # 支付宝公钥
    alipay_sandbox: bool = True  # 是否使用沙箱环境
    
    # 微信支付配置
    wechat_appid: str  # 微信应用ID
    wechat_mchid: str  # 微信商户ID
    wechat_api_key: str  # 微信API密钥
    wechat_sandbox: bool = True  # 是否使用沙箱环境
    
    # Celery配置
    celery_broker_url: str  # Celery消息代理URL
    celery_result_backend: str  # Celery结果后端URL
    
    # 日志配置
    log_level: str = "INFO"  # 日志级别
    
    class Config:
        env_file = ".env"  # 环境变量文件
        case_sensitive = False  # 不区分大小写


settings = Settings()  # 创建配置实例
