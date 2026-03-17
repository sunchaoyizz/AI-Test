from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.database.session import get_db
from app.users.models import User
from app.users.auth import get_current_active_user
from app.ai.models import AIRequest, AIRequestStatus, AIRequestType
from app.ai.schemas import (
    AIRequest as AIRequestSchema, TextGenerationRequest, TextGenerationResponse,
    ImageGenerationRequest, ImageGenerationResponse, VideoGenerationRequest, VideoGenerationResponse,
    ImageHistoryItem
)
from app.ai.services import AIService


router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/text/generate", response_model=TextGenerationResponse)
async def generate_text(
    request_data: TextGenerationRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await AIService.generate_text(db, request_data, current_user.id)
    return result


@router.post("/image/generate", response_model=ImageGenerationResponse)
async def generate_image(
    request_data: ImageGenerationRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await AIService.generate_image(db, request_data, current_user.id)
    return result


@router.get("/image/history", response_model=List[ImageHistoryItem])
async def get_my_image_history(
    limit: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    stmt = (
        select(AIRequest)
        .where(AIRequest.user_id == current_user.id)
        .where(AIRequest.request_type == AIRequestType.IMAGE)
        .where(AIRequest.status == AIRequestStatus.COMPLETED)
        .where(AIRequest.result.isnot(None))
        .where(AIRequest.result != "")
        .order_by(AIRequest.created_at.desc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    requests = result.scalars().all()

    return [
        ImageHistoryItem(
            request_id=request.id,
            prompt=request.prompt,
            image_url=request.result,
            created_at=request.created_at
        )
        for request in requests
    ]


@router.post("/video/generate", response_model=VideoGenerationResponse)
async def generate_video(
    request_data: VideoGenerationRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await AIService.generate_video(db, request_data, current_user.id)
    return result


@router.get("/requests/me", response_model=List[AIRequestSchema])
async def get_my_ai_requests(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(AIRequest).where(AIRequest.user_id == current_user.id).offset(skip).limit(limit))
    requests = result.scalars().all()
    return requests


@router.get("/requests", response_model=List[AIRequestSchema])
async def get_all_ai_requests(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    # 只有管理员可以查看所有AI请求
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    result = await db.execute(select(AIRequest).offset(skip).limit(limit))
    requests = result.scalars().all()
    return requests


@router.get("/requests/{request_id}", response_model=AIRequestSchema)
async def get_ai_request(
    request_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    ai_request = await AIService.get_ai_request(db, request_id)
    if not ai_request:
        raise HTTPException(status_code=404, detail="AI request not found")
    
    # 只有请求所属用户或管理员可以查看
    if ai_request.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    return ai_request
