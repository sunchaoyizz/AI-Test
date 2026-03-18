from typing import List

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.models import AIRequest, AIRequestStatus, AIRequestType
from app.ai.schemas import (
    AIRequest as AIRequestSchema,
    AIRequestStatusResponse,
    DeleteImageHistoryResponse,
    DeleteVideoHistoryResponse,
    ImageGenerationRequest,
    ImageGenerationResponse,
    ImageHistoryItem,
    TextGenerationRequest,
    TextGenerationResponse,
    VideoGenerationRequest,
    VideoGenerationResponse,
    VideoHistoryItem,
)
from app.ai.services import AIService
from app.database.session import get_db
from app.users.auth import get_current_active_user
from app.users.models import User


router = APIRouter(prefix="/ai", tags=["ai"])


def _video_playback_path(request_id: int) -> str:
    return f"/ai/video/{request_id}/content"


def _build_request_status_message(ai_request: AIRequest) -> str:
    request_label = {
        AIRequestType.TEXT: "文字",
        AIRequestType.IMAGE: "图片",
        AIRequestType.VIDEO: "视频",
    }.get(ai_request.request_type, "内容")

    if ai_request.status == AIRequestStatus.PENDING:
        return f"{request_label}生成任务已提交，正在排队中。"
    if ai_request.status == AIRequestStatus.PROCESSING:
        return f"{request_label}正在生成中，请稍候。"
    if ai_request.status == AIRequestStatus.COMPLETED:
        return f"{request_label}生成成功。"
    if ai_request.status == AIRequestStatus.FAILED:
        return ai_request.error_message or f"{request_label}生成失败，请稍后重试。"
    return f"{request_label}任务状态已更新。"


def _serialize_request_status(ai_request: AIRequest) -> AIRequestStatusResponse:
    image_url = None
    video_url = None

    if ai_request.status == AIRequestStatus.COMPLETED and ai_request.result:
        if ai_request.request_type == AIRequestType.IMAGE:
            image_url = ai_request.result
        elif ai_request.request_type == AIRequestType.VIDEO:
            video_url = _video_playback_path(ai_request.id)

    return AIRequestStatusResponse(
        request_id=ai_request.id,
        request_type=ai_request.request_type,
        status=ai_request.status,
        message=_build_request_status_message(ai_request),
        image_url=image_url,
        video_url=video_url,
        error_message=ai_request.error_message,
    )


async def _get_user_ai_request(
    request_id: int,
    request_type: AIRequestType,
    current_user: User,
    db: AsyncSession,
) -> AIRequest:
    stmt = (
        select(AIRequest)
        .where(AIRequest.id == request_id)
        .where(AIRequest.user_id == current_user.id)
        .where(AIRequest.request_type == request_type)
    )
    result = await db.execute(stmt)
    ai_request = result.scalars().first()
    if not ai_request:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="记录不存在或无权访问。")
    return ai_request


@router.post("/text/generate", response_model=TextGenerationResponse)
async def generate_text(
    request_data: TextGenerationRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await AIService.generate_text(db, request_data, current_user.id)


@router.post("/image/generate", response_model=ImageGenerationResponse)
async def generate_image(
    request_data: ImageGenerationRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await AIService.enqueue_image_generation(db, request_data, current_user.id)


@router.get("/image/history", response_model=List[ImageHistoryItem])
async def get_my_image_history(
    limit: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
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
            created_at=request.created_at,
        )
        for request in requests
    ]


@router.delete("/image/history/{request_id}", response_model=DeleteImageHistoryResponse)
async def delete_image_history_item(
    request_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    ai_request = await _get_user_ai_request(request_id, AIRequestType.IMAGE, current_user, db)
    await db.delete(ai_request)
    await db.commit()
    return DeleteImageHistoryResponse(message="历史图片已删除。")


@router.post("/video/generate", response_model=VideoGenerationResponse)
async def generate_video(
    request_data: VideoGenerationRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    return await AIService.enqueue_video_generation(db, request_data, current_user.id)


@router.get("/video/history", response_model=List[VideoHistoryItem])
async def get_my_video_history(
    limit: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(AIRequest)
        .where(AIRequest.user_id == current_user.id)
        .where(AIRequest.request_type == AIRequestType.VIDEO)
        .where(AIRequest.status == AIRequestStatus.COMPLETED)
        .where(AIRequest.result.isnot(None))
        .where(AIRequest.result != "")
        .order_by(AIRequest.created_at.desc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    requests = result.scalars().all()

    return [
        VideoHistoryItem(
            request_id=request.id,
            prompt=request.prompt,
            video_url=_video_playback_path(request.id),
            created_at=request.created_at,
        )
        for request in requests
    ]


@router.delete("/video/history/{request_id}", response_model=DeleteVideoHistoryResponse)
async def delete_video_history_item(
    request_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    ai_request = await _get_user_ai_request(request_id, AIRequestType.VIDEO, current_user, db)

    if ai_request.result and AIService.is_local_video_result(ai_request.result):
        local_video_path = AIService.resolve_local_video_path(ai_request.result)
        if local_video_path.exists():
            try:
                local_video_path.unlink()
            except OSError as exc:
                raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="?????????????????") from exc

    await db.delete(ai_request)
    await db.commit()
    return DeleteVideoHistoryResponse(message="????????")


@router.get("/video/{request_id}/content")
async def get_video_content(
    request_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    ai_request = await _get_user_ai_request(request_id, AIRequestType.VIDEO, current_user, db)
    if ai_request.status != AIRequestStatus.COMPLETED or not ai_request.result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="视频结果尚不可用。")

    if AIService.is_local_video_result(ai_request.result):
        local_video_path = AIService.resolve_local_video_path(ai_request.result)
        if not local_video_path.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="历史视频文件不存在，请重新生成。")

        return FileResponse(
            path=str(local_video_path),
            media_type="video/mp4",
            filename=local_video_path.name,
            headers={"Cache-Control": "private, max-age=3600"},
        )

    try:
        async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as client:
            upstream = await client.get(
                ai_request.result,
                headers={
                    "User-Agent": "Mozilla/5.0 CodexVideoProxy",
                    "Accept": "video/*,*/*",
                },
            )
            upstream.raise_for_status()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in {403, 404}:
            raise HTTPException(status_code=status.HTTP_410_GONE, detail="历史视频源已失效，请重新生成。") from exc
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"视频源访问失败（HTTP {exc.response.status_code}）。",
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="视频源请求失败，请稍后重试。") from exc

    media_type = upstream.headers.get("content-type", "video/mp4")
    return Response(
        content=upstream.content,
        media_type=media_type,
        headers={"Cache-Control": "private, max-age=3600"},
    )


@router.get("/requests/me", response_model=List[AIRequestSchema])
async def get_my_ai_requests(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(AIRequest).where(AIRequest.user_id == current_user.id).offset(skip).limit(limit))
    return result.scalars().all()


@router.get("/requests", response_model=List[AIRequestSchema])
async def get_all_ai_requests(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    result = await db.execute(select(AIRequest).offset(skip).limit(limit))
    return result.scalars().all()


@router.get("/requests/{request_id}/status", response_model=AIRequestStatusResponse)
async def get_ai_request_status(
    request_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    ai_request = await AIService.get_ai_request(db, request_id)
    if not ai_request:
        raise HTTPException(status_code=404, detail="AI request not found")

    if ai_request.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    return _serialize_request_status(ai_request)


@router.get("/requests/{request_id}", response_model=AIRequestSchema)
async def get_ai_request(
    request_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    ai_request = await AIService.get_ai_request(db, request_id)
    if not ai_request:
        raise HTTPException(status_code=404, detail="AI request not found")

    if ai_request.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not enough permissions")

    return ai_request
