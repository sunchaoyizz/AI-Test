from datetime import datetime
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator


class AIRequestType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"


class AIRequestStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class AIRequestBase(BaseModel):
    prompt: str = Field(..., min_length=1)
    request_type: AIRequestType


class AIRequestCreate(AIRequestBase):
    pass


class AIRequestUpdate(BaseModel):
    status: Optional[AIRequestStatus] = None
    result: Optional[str] = None
    error_message: Optional[str] = None


class AIRequestInDB(AIRequestBase):
    id: int
    user_id: int
    status: AIRequestStatus
    result: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AIRequest(AIRequestInDB):
    pass


class TextGenerationRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    max_tokens: int = Field(1000, ge=1, le=5000)
    temperature: float = Field(0.7, ge=0.1, le=1.0)


class TextGenerationResponse(BaseModel):
    text: str
    request_id: int


class ImageGenerationRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=800)
    size: str = Field(
        "1328x1328",
        pattern=r'^(1024x1024|1024x1536|1536x1024|1328x1328|1472x1104|1584x1056|1664x936|2016x864|2048x2048|2304x1728|2496x1664|2560x1440|3024x1296)$'
    )
    use_pre_llm: bool = Field(True)
    seed: int = Field(-1, ge=-1)


class ImageGenerationResponse(BaseModel):
    request_id: int
    status: AIRequestStatus
    message: str
    image_url: Optional[str] = None


class ImageHistoryItem(BaseModel):
    request_id: int
    prompt: str
    image_url: str
    created_at: datetime


class DeleteImageHistoryResponse(BaseModel):
    message: str


class DeleteVideoHistoryResponse(BaseModel):
    message: str


class VideoGenerationRequest(BaseModel):
    prompt: Optional[str] = Field(default=None, max_length=800)
    image_urls: Optional[list[str]] = None
    binary_data_base64: Optional[list[str]] = None
    seed: int = Field(-1, ge=-1)
    frames: Literal[121, 241] = 121
    aspect_ratio: Literal["16:9", "4:3", "1:1", "3:4", "9:16", "21:9"] = "16:9"

    @model_validator(mode='after')
    def validate_video_input(self):
        prompt = (self.prompt or '').strip()
        has_image_urls = bool(self.image_urls)
        has_binary = bool(self.binary_data_base64)

        if not prompt and not has_image_urls and not has_binary:
            raise ValueError('提示词、图片 URL 或上传图片至少需要提供一项。')
        if has_image_urls and has_binary:
            raise ValueError('image_urls 和 binary_data_base64 不能同时传入。')
        if has_image_urls and len(self.image_urls) != 1:
            raise ValueError('image_urls 仅支持传入 1 张图片。')
        if has_binary and len(self.binary_data_base64) != 1:
            raise ValueError('binary_data_base64 仅支持传入 1 张图片。')

        self.prompt = prompt or None
        return self


class VideoGenerationResponse(BaseModel):
    request_id: int
    status: AIRequestStatus
    message: str
    video_url: Optional[str] = None
    task_id: Optional[str] = None


class VideoHistoryItem(BaseModel):
    request_id: int
    prompt: str
    video_url: str
    created_at: datetime


class AIRequestStatusResponse(BaseModel):
    request_id: int
    request_type: AIRequestType
    status: AIRequestStatus
    message: str
    image_url: Optional[str] = None
    video_url: Optional[str] = None
    error_message: Optional[str] = None
