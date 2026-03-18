import asyncio
import datetime
import hashlib
import hmac
import json
import urllib.parse
from pathlib import Path
from typing import Any, Dict, Optional

import httpx
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.models import AIRequest, AIRequestStatus, AIRequestType
from app.ai.schemas import (
    AIRequestCreate,
    AIRequestUpdate,
    ImageGenerationRequest,
    TextGenerationRequest,
    VideoGenerationRequest,
)
from app.config.settings import settings


COMMON_VISUAL_ERROR_MESSAGES = {
    50411: '输入图片前审核未通过',
    50511: '输出图片后审核未通过',
    50412: '输入文本前审核未通过',
    50512: '输出文本后审核未通过',
    50413: '输入文本含敏感词、版权词等审核不通过',
    50518: '输入版权图前审核未通过',
    50519: '输出版权图后审核未通过',
    50520: '审核服务异常',
    50521: '版权词服务异常',
    50522: '版权图服务异常',
    50429: '请求频率过高，请稍后再试',
    50430: '并发请求数超限，请稍后再试',
    50500: '内部错误',
    50501: '内部算法错误',
}

VIDEO_PENDING_STATUSES = {
    'pending',
    'queued',
    'queueing',
    'in_queue',
    'processing',
    'running',
    'generating',
    'submitted',
    'submitting',
}
VIDEO_SUCCESS_STATUSES = {'done', 'success', 'succeeded', 'completed', 'finished'}
VIDEO_FAILED_STATUS_MESSAGES = {
    'failed': '视频生成失败，请稍后重试。',
    'error': '视频生成失败，请稍后重试。',
    'not_found': '视频任务不存在，可能已过期，请重新生成。',
    'expired': '视频任务已过期，请重新生成。',
    'canceled': '视频生成任务已取消。',
    'cancelled': '视频生成任务已取消。',
}


LOCAL_VIDEO_RESULT_PREFIX = 'local://'
LOCAL_STORAGE_ROOT = Path(__file__).resolve().parents[2] / 'storage'
LOCAL_VIDEO_STORAGE_DIR = LOCAL_STORAGE_ROOT / 'videos'

def sign(key, msg):
    return hmac.new(key, msg.encode('utf-8'), hashlib.sha256).digest()


def getSignatureKey(key, dateStamp, regionName, serviceName):
    if isinstance(key, str):
        kDate = sign(key.encode('utf-8'), dateStamp)
    else:
        kDate = sign(key, dateStamp)
    kRegion = sign(kDate, regionName)
    kService = sign(kRegion, serviceName)
    kSigning = sign(kService, 'request')
    return kSigning


def formatQuery(parameters):
    request_parameters_init = ''
    for key in sorted(parameters):
        encoded_key = urllib.parse.quote(str(key), safe='')
        encoded_value = urllib.parse.quote(str(parameters[key]), safe='')
        request_parameters_init += encoded_key + '=' + encoded_value + '&'
    return request_parameters_init[:-1]


async def signV4Request(access_key, secret_key, service, region, endpoint, method, req_query, req_body):
    if access_key is None or secret_key is None:
        raise HTTPException(status_code=401, detail='No access key is available')

    t = datetime.datetime.utcnow()
    current_date = t.strftime('%Y%m%dT%H%M%SZ')
    datestamp = t.strftime('%Y%m%d')
    canonical_uri = '/'
    canonical_querystring = req_query
    host = endpoint.replace('https://', '').replace('http://', '')

    if not req_body:
        payload_hash = hashlib.sha256(b'').hexdigest()
        signed_headers = 'host;x-content-sha256;x-date'
        canonical_headers = 'host:' + host + '\n' + 'x-content-sha256:' + payload_hash + '\n' + 'x-date:' + current_date + '\n'
        content_type = None
    else:
        payload_hash = hashlib.sha256(req_body.encode('utf-8')).hexdigest()
        signed_headers = 'content-type;host;x-content-sha256;x-date'
        content_type = 'application/json'
        canonical_headers = 'content-type:' + content_type + '\n' + 'host:' + host + '\n' + 'x-content-sha256:' + payload_hash + '\n' + 'x-date:' + current_date + '\n'

    canonical_request = method + '\n' + canonical_uri + '\n' + canonical_querystring + '\n' + canonical_headers + '\n' + signed_headers + '\n' + payload_hash
    algorithm = 'HMAC-SHA256'
    credential_scope = datestamp + '/' + region + '/' + service + '/' + 'request'
    string_to_sign = algorithm + '\n' + current_date + '\n' + credential_scope + '\n' + hashlib.sha256(canonical_request.encode('utf-8')).hexdigest()
    signing_key = getSignatureKey(secret_key, datestamp, region, service)
    signature = hmac.new(signing_key, string_to_sign.encode('utf-8'), hashlib.sha256).hexdigest()

    authorization_header = algorithm + ' ' + 'Credential=' + access_key + '/' + credential_scope + ', ' + 'SignedHeaders=' + signed_headers + ', ' + 'Signature=' + signature

    headers = {
        'X-Date': current_date,
        'Authorization': authorization_header,
        'X-Content-Sha256': payload_hash,
    }
    if content_type:
        headers['Content-Type'] = content_type

    request_url = endpoint + '?' + canonical_querystring
    return request_url, headers


class AIService:
    @staticmethod
    async def create_ai_request(db: AsyncSession, request_data: AIRequestCreate, user_id: int) -> AIRequest:
        db_request = AIRequest(
            user_id=user_id,
            prompt=request_data.prompt,
            request_type=request_data.request_type,
            status=AIRequestStatus.PENDING,
        )
        db.add(db_request)
        await db.commit()
        await db.refresh(db_request)
        return db_request

    @staticmethod
    async def get_ai_request(db: AsyncSession, request_id: int) -> Optional[AIRequest]:
        result = await db.execute(select(AIRequest).where(AIRequest.id == request_id))
        return result.scalars().first()

    @staticmethod
    async def update_ai_request(db: AsyncSession, request_id: int, request_update: AIRequestUpdate) -> Optional[AIRequest]:
        db_request = await AIService.get_ai_request(db, request_id)
        if not db_request:
            return None

        update_data = request_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_request, field, value)

        await db.commit()
        await db.refresh(db_request)
        return db_request

    @staticmethod
    async def mark_ai_request_processing(db: AsyncSession, request_id: int) -> None:
        await AIService.update_ai_request(
            db,
            request_id,
            AIRequestUpdate(status=AIRequestStatus.PROCESSING, error_message=None),
        )

    @staticmethod
    def _normalize_api_code(payload: Dict[str, Any]) -> Optional[int]:
        for key in ('code', 'status'):
            value = payload.get(key)
            if isinstance(value, int):
                return value
            if isinstance(value, str) and value.isdigit():
                return int(value)
        return None

    @staticmethod
    def _build_business_error_message(payload: Dict[str, Any], default_message: str) -> str:
        code = AIService._normalize_api_code(payload)
        raw_message = payload.get('message') or payload.get('msg') or payload.get('Message') or default_message
        base_message = COMMON_VISUAL_ERROR_MESSAGES.get(code, raw_message)
        if code is None:
            return base_message
        if str(code) in base_message:
            return base_message
        return f'{base_message}（错误码 {code}）'

    @staticmethod
    def _parse_embedded_payload(value: Any) -> Any:
        if isinstance(value, (dict, list)):
            return value
        if not isinstance(value, str) or not value:
            return None

        candidates = [value]
        try:
            import base64
            decoded_value = base64.b64decode(value.encode('utf-8'), validate=True).decode('utf-8')
            candidates.append(decoded_value)
        except Exception:
            pass

        for candidate in candidates:
            try:
                return json.loads(candidate)
            except Exception:
                continue
        return None

    @staticmethod
    def _extract_first_url(payload: Any, direct_keys: tuple[str, ...], list_keys: tuple[str, ...]) -> Optional[str]:
        if isinstance(payload, dict):
            for key in direct_keys:
                value = payload.get(key)
                if isinstance(value, str) and value:
                    return value

            for key in list_keys:
                value = payload.get(key)
                if isinstance(value, list) and value:
                    first_item = value[0]
                    if isinstance(first_item, str) and first_item:
                        return first_item
                    nested = AIService._extract_first_url(first_item, direct_keys, list_keys)
                    if nested:
                        return nested

            for key in ('result', 'resp_data', 'data'):
                if key in payload:
                    parsed = AIService._parse_embedded_payload(payload[key])
                    extracted = AIService._extract_first_url(parsed, direct_keys, list_keys)
                    if extracted:
                        return extracted

            for value in payload.values():
                extracted = AIService._extract_first_url(value, direct_keys, list_keys)
                if extracted:
                    return extracted

        if isinstance(payload, list):
            for item in payload:
                extracted = AIService._extract_first_url(item, direct_keys, list_keys)
                if extracted:
                    return extracted

        return None

    @staticmethod
    def _extract_image_url(data: Dict[str, Any]) -> str:
        binary_data = data.get('binary_data_base64')
        if isinstance(binary_data, list) and binary_data:
            return f'data:image/png;base64,{binary_data[0]}'

        image_url = AIService._extract_first_url(data, ('image_url',), ('image_urls', 'images', 'primary_array'))
        if image_url:
            return image_url
        raise HTTPException(status_code=500, detail='未返回图片结果，请稍后重试。')

    @staticmethod
    def _extract_video_url(data: Dict[str, Any]) -> Optional[str]:
        return AIService._extract_first_url(data, ('video_url', 'url'), ('video_urls', 'urls'))

    @staticmethod
    def is_local_video_result(result_value: Optional[str]) -> bool:
        return isinstance(result_value, str) and result_value.startswith(LOCAL_VIDEO_RESULT_PREFIX)

    @staticmethod
    def resolve_local_video_path(result_value: str) -> Path:
        relative_path = result_value.removeprefix(LOCAL_VIDEO_RESULT_PREFIX).lstrip('/\\')
        resolved_path = (LOCAL_STORAGE_ROOT / relative_path).resolve()
        storage_root = LOCAL_STORAGE_ROOT.resolve()
        if resolved_path != storage_root and storage_root not in resolved_path.parents:
            raise HTTPException(status_code=400, detail='??????????')
        return resolved_path

    @staticmethod
    def _build_local_video_result_value(request_id: int, extension: str = 'mp4') -> str:
        return f"{LOCAL_VIDEO_RESULT_PREFIX}videos/{request_id}.{extension}"

    @staticmethod
    async def _cache_video_locally(request_id: int, source_url: str) -> str:
        LOCAL_VIDEO_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
        target_path = LOCAL_VIDEO_STORAGE_DIR / f"{request_id}.mp4"

        try:
            async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as client:
                response = await client.get(
                    source_url,
                    headers={
                        'User-Agent': 'Mozilla/5.0 CodexVideoCache',
                        'Accept': 'video/*,*/*',
                    },
                )
                response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in {403, 404}:
                raise HTTPException(status_code=500, detail='????????????????????????') from exc
            raise HTTPException(status_code=500, detail=f'?????????HTTP {exc.response.status_code}??') from exc
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=500, detail='???????????????') from exc

        target_path.write_bytes(response.content)
        return AIService._build_local_video_result_value(request_id)

    @staticmethod
    async def _post_visual_request(endpoint: str, action: str, version: str, body_params: Dict[str, Any]) -> Dict[str, Any]:
        formatted_query = formatQuery({'Action': action, 'Version': version})
        formatted_body = json.dumps(body_params, ensure_ascii=False)
        request_url, headers = await signV4Request(
            settings.jimeng_access_key,
            settings.jimeng_secret_key,
            settings.jimeng_api_service,
            settings.jimeng_api_region,
            endpoint,
            'POST',
            formatted_query,
            formatted_body,
        )

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(request_url, headers=headers, data=formatted_body)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                try:
                    error_payload = exc.response.json()
                except Exception:
                    error_payload = {}
                raise HTTPException(
                    status_code=500,
                    detail=AIService._build_business_error_message(error_payload, '请求火山引擎接口失败。'),
                ) from exc

        try:
            return response.json()
        except Exception as exc:
            raise HTTPException(status_code=500, detail='接口返回内容不是合法 JSON。') from exc

    @staticmethod
    async def generate_text(db: AsyncSession, request_data: TextGenerationRequest, user_id: int) -> Dict[str, Any]:
        ai_request = await AIService.create_ai_request(
            db,
            AIRequestCreate(prompt=request_data.prompt, request_type=AIRequestType.TEXT),
            user_id,
        )

        try:
            generated_text = f'This is a generated response for your prompt: {request_data.prompt}'
            await AIService.update_ai_request(
                db,
                ai_request.id,
                AIRequestUpdate(status=AIRequestStatus.COMPLETED, result=generated_text),
            )
            return {'text': generated_text, 'request_id': ai_request.id}
        except Exception as exc:
            await AIService.update_ai_request(
                db,
                ai_request.id,
                AIRequestUpdate(status=AIRequestStatus.FAILED, error_message=str(exc)),
            )
            raise HTTPException(status_code=500, detail=f'Text generation failed: {str(exc)}')

    @staticmethod
    async def enqueue_image_generation(db: AsyncSession, request_data: ImageGenerationRequest, user_id: int) -> Dict[str, Any]:
        ai_request = await AIService.create_ai_request(
            db,
            AIRequestCreate(prompt=request_data.prompt, request_type=AIRequestType.IMAGE),
            user_id,
        )
        from app.celery.tasks import process_ai_image_generation

        process_ai_image_generation.delay(ai_request.id, request_data.model_dump())
        return {
            'request_id': ai_request.id,
            'status': AIRequestStatus.PENDING,
            'message': '图片生成任务已提交，正在生成中。',
            'image_url': None,
        }

    @staticmethod
    async def run_image_generation(db: AsyncSession, request_id: int, request_data: ImageGenerationRequest) -> str:
        await AIService.mark_ai_request_processing(db, request_id)
        try:
            size = request_data.size
            width, height = 1328, 1328
            if size == '1024x1024':
                width, height = 1024, 1024
            elif size == '1024x1536':
                width, height = 1024, 1536
            elif size == '1536x1024':
                width, height = 1536, 1024
            elif size == '1472x1104':
                width, height = 1472, 1104
            elif size == '1584x1056':
                width, height = 1584, 1056
            elif size == '1664x936':
                width, height = 1664, 936
            elif size == '2016x864':
                width, height = 2016, 864
            elif size == '2048x2048':
                width, height = 2048, 2048
            elif size == '2304x1728':
                width, height = 2304, 1728
            elif size == '2496x1664':
                width, height = 2496, 1664
            elif size == '2560x1440':
                width, height = 2560, 1440
            elif size == '3024x1296':
                width, height = 3024, 1296

            body_params = {
                'req_key': 'jimeng_t2i_v30',
                'prompt': request_data.prompt[:800],
                'use_pre_llm': request_data.use_pre_llm,
                'seed': request_data.seed,
                'width': width,
                'height': height,
            }
            result = await AIService._post_visual_request(
                settings.jimeng_api_url,
                settings.jimeng_api_action,
                settings.jimeng_api_version,
                body_params,
            )

            code = AIService._normalize_api_code(result)
            if code != 10000:
                raise HTTPException(
                    status_code=500,
                    detail=AIService._build_business_error_message(result, '图片生成失败，请稍后重试。'),
                )

            data = result.get('data') or {}
            image_url = AIService._extract_image_url(data)
            await AIService.update_ai_request(
                db,
                request_id,
                AIRequestUpdate(status=AIRequestStatus.COMPLETED, result=image_url, error_message=None),
            )
            return image_url
        except HTTPException as exc:
            await AIService.update_ai_request(
                db,
                request_id,
                AIRequestUpdate(status=AIRequestStatus.FAILED, error_message=str(exc.detail)),
            )
            raise
        except Exception as exc:
            message = str(exc)
            await AIService.update_ai_request(
                db,
                request_id,
                AIRequestUpdate(status=AIRequestStatus.FAILED, error_message=message),
            )
            raise HTTPException(status_code=500, detail=message)

    @staticmethod
    async def _poll_video_result(task_id: str) -> tuple[str, str]:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + settings.jimeng_video_poll_timeout_seconds

        while True:
            result = await AIService._post_visual_request(
                settings.jimeng_video_api_url,
                settings.jimeng_video_query_action,
                settings.jimeng_video_api_version,
                {'req_key': settings.jimeng_video_req_key, 'task_id': task_id},
            )

            code = AIService._normalize_api_code(result)
            if code != 10000:
                raise HTTPException(
                    status_code=500,
                    detail=AIService._build_business_error_message(result, '查询视频生成结果失败，请稍后重试。'),
                )

            data = result.get('data') or {}
            status_value = str(data.get('status') or '').strip().lower()
            video_url = AIService._extract_video_url(data)

            if video_url and (not status_value or status_value in VIDEO_SUCCESS_STATUSES):
                return video_url, status_value or 'done'

            if status_value in VIDEO_PENDING_STATUSES or not status_value:
                if loop.time() >= deadline:
                    raise HTTPException(status_code=500, detail='视频生成超时，请稍后重试。')
                await asyncio.sleep(settings.jimeng_video_poll_interval_seconds)
                continue

            error_message = (
                data.get('message')
                or data.get('error')
                or data.get('error_message')
                or VIDEO_FAILED_STATUS_MESSAGES.get(status_value)
                or f'视频生成失败，任务状态为 {status_value}。'
            )
            raise HTTPException(status_code=500, detail=error_message)

    @staticmethod
    async def enqueue_video_generation(db: AsyncSession, request_data: VideoGenerationRequest, user_id: int) -> Dict[str, Any]:
        display_prompt = request_data.prompt or '图生视频任务'
        ai_request = await AIService.create_ai_request(
            db,
            AIRequestCreate(prompt=display_prompt, request_type=AIRequestType.VIDEO),
            user_id,
        )
        from app.celery.tasks import process_ai_video_generation

        process_ai_video_generation.delay(ai_request.id, request_data.model_dump())
        return {
            'request_id': ai_request.id,
            'status': AIRequestStatus.PENDING,
            'message': '视频生成任务已提交，正在生成中。',
            'video_url': None,
            'task_id': None,
        }

    @staticmethod
    async def run_video_generation(db: AsyncSession, request_id: int, request_data: VideoGenerationRequest) -> Dict[str, Any]:
        await AIService.mark_ai_request_processing(db, request_id)
        try:
            body_params: Dict[str, Any] = {
                'req_key': settings.jimeng_video_req_key,
                'seed': request_data.seed,
                'frames': request_data.frames,
                'aspect_ratio': request_data.aspect_ratio,
            }
            if request_data.prompt:
                body_params['prompt'] = request_data.prompt[:800]
            if request_data.image_urls:
                body_params['image_urls'] = request_data.image_urls
            if request_data.binary_data_base64:
                body_params['binary_data_base64'] = request_data.binary_data_base64

            submit_result = await AIService._post_visual_request(
                settings.jimeng_video_api_url,
                settings.jimeng_video_submit_action,
                settings.jimeng_video_api_version,
                body_params,
            )

            code = AIService._normalize_api_code(submit_result)
            if code != 10000:
                raise HTTPException(
                    status_code=500,
                    detail=AIService._build_business_error_message(submit_result, '提交视频生成任务失败，请稍后重试。'),
                )

            submit_data = submit_result.get('data') or {}
            task_id = submit_data.get('task_id') or submit_data.get('id')
            if not task_id:
                raise HTTPException(status_code=500, detail='视频任务提交成功，但接口未返回 task_id。')

            video_url, task_status = await AIService._poll_video_result(str(task_id))
            stored_video_result = await AIService._cache_video_locally(request_id, video_url)
            await AIService.update_ai_request(
                db,
                request_id,
                AIRequestUpdate(status=AIRequestStatus.COMPLETED, result=stored_video_result, error_message=None),
            )
            return {'video_url': stored_video_result, 'task_id': str(task_id), 'status': task_status}
        except HTTPException as exc:
            await AIService.update_ai_request(
                db,
                request_id,
                AIRequestUpdate(status=AIRequestStatus.FAILED, error_message=str(exc.detail)),
            )
            raise
        except Exception as exc:
            message = str(exc)
            await AIService.update_ai_request(
                db,
                request_id,
                AIRequestUpdate(status=AIRequestStatus.FAILED, error_message=message),
            )
            raise HTTPException(status_code=500, detail=f'Video generation failed: {message}')
