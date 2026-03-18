from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # ????
    app_name: str = "FastAPI Project"
    app_version: str = "1.0.0"
    app_description: str = "A modular FastAPI project with user management, payment integration, and AI capabilities"

    # ?????
    database_url: str

    # ????
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # ???????
    doubao_api_key: str
    doubao_model: str = "doubao-pro-1.5"

    # ?? AI ????
    jimeng_access_key: str
    jimeng_secret_key: str
    jimeng_api_region: str = "cn-beijing"
    jimeng_api_service: str = "cv"

    # ?? AI ?????
    jimeng_api_url: str = "https://visual.cn-beijing.volcengineapi.com"
    jimeng_api_action: str = "CVProcess"
    jimeng_api_version: str = "2022-08-31"

    # ?? AI ??????
    jimeng_video_api_url: str = "https://visual.volcengineapi.com"
    jimeng_video_submit_action: str = "CVSync2AsyncSubmitTask"
    jimeng_video_query_action: str = "CVSync2AsyncGetResult"
    jimeng_video_api_version: str = "2022-08-31"
    jimeng_video_req_key: str = "jimeng_ti2v_v30_pro"
    jimeng_video_poll_interval_seconds: float = 5.0
    jimeng_video_poll_timeout_seconds: int = 300

    # ?????
    alipay_app_id: str
    alipay_private_key: str
    alipay_public_key: str
    alipay_sandbox: bool = True

    # ??????
    wechat_appid: str
    wechat_mchid: str
    wechat_api_key: str
    wechat_sandbox: bool = True

    # Celery??
    celery_broker_url: str
    celery_result_backend: str

    # ????
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
