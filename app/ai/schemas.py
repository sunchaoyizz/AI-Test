from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from enum import Enum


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
    size: str = Field("1328x1328", pattern="^(1024x1024|1024x1536|1536x1024|1328x1328|1472x1104|1584x1056|1664x936|2016x864|2048x2048|2304x1728|2496x1664|2560x1440|3024x1296)$")
    use_pre_llm: bool = Field(True)
    seed: int = Field(-1, ge=-1)


class ImageGenerationResponse(BaseModel):
    image_url: str
    request_id: int


class ImageHistoryItem(BaseModel):
    request_id: int
    prompt: str
    image_url: str
    created_at: datetime


class VideoGenerationRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    duration: int = Field(10, ge=5, le=60)
    resolution: str = Field("720p", pattern="^(720p|1080p)$")


class VideoGenerationResponse(BaseModel):
    video_url: str
    request_id: int