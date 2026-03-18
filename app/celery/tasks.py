import asyncio
from typing import Any

import app.ai.models  # noqa: F401
import app.payments.models  # noqa: F401
import app.users.models  # noqa: F401
from app.ai.models import AIRequestStatus
from app.ai.schemas import AIRequestUpdate, ImageGenerationRequest, TextGenerationRequest, VideoGenerationRequest
from app.ai.services import AIService
from app.celery import celery_app
from app.database.session import AsyncSessionLocal
from app.payments.models import PaymentStatus
from app.payments.services import PaymentService


async def _run_with_session(callback):
    async with AsyncSessionLocal() as db:
        return await callback(db)


@celery_app.task(name="app.celery.tasks.process_ai_text_generation")
def process_ai_text_generation(request_id: int, request_data: dict[str, Any]):
    payload = TextGenerationRequest.model_validate(request_data)

    async def _execute(db):
        await AIService.mark_ai_request_processing(db, request_id)
        generated_text = f"This is a generated response for your prompt: {payload.prompt}"
        await AIService.update_ai_request(
            db,
            request_id,
            AIRequestUpdate(status=AIRequestStatus.COMPLETED, result=generated_text, error_message=None),
        )
        return generated_text

    return asyncio.run(_run_with_session(_execute))


@celery_app.task(name="app.celery.tasks.process_ai_image_generation")
def process_ai_image_generation(request_id: int, request_data: dict[str, Any]):
    payload = ImageGenerationRequest.model_validate(request_data)

    async def _execute(db):
        return await AIService.run_image_generation(db, request_id, payload)

    return asyncio.run(_run_with_session(_execute))


@celery_app.task(name="app.celery.tasks.process_ai_video_generation")
def process_ai_video_generation(request_id: int, request_data: dict[str, Any]):
    payload = VideoGenerationRequest.model_validate(request_data)

    async def _execute(db):
        return await AIService.run_video_generation(db, request_id, payload)

    return asyncio.run(_run_with_session(_execute))


@celery_app.task(name="app.celery.tasks.process_payment_callback")
def process_payment_callback(order_id: str, transaction_id: str, status: str):
    payment_status = PaymentStatus(status)

    async def _execute(db):
        await PaymentService.process_payment_callback(db, order_id, transaction_id, payment_status)
        return "Payment callback processed successfully"

    return asyncio.run(_run_with_session(_execute))


@celery_app.task(name="app.celery.tasks.send_email")
def send_email(email: str, subject: str, body: str):
    print(f"Sending email to {email} with subject: {subject}")
    return "Email sent successfully"

